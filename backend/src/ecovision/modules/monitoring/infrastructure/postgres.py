from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.modules.monitoring.application.use_cases import NearbyPoint, PointState
from ecovision.modules.monitoring.application.views import (
    PointDetail,
    PointHistoryEntry,
    PointSummary,
    PublicPoint,
    PublicPointDetail,
    Verification,
)
from ecovision.modules.monitoring.domain.model import CleanupDecision, CriticalPointStatus
from ecovision.shared.kernel import VersionConflict


class PostgresCriticalPointRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def code_exists(self, code: str) -> bool:
        return bool(
            self._conn.execute(
                text(
                    "SELECT EXISTS (SELECT 1 FROM monitoring.critical_points"
                    " WHERE public_code = :c)"
                ),
                {"c": code},
            ).scalar_one()
        )

    def add(
        self,
        *,
        point_id: UUID,
        public_code: str,
        lat: float,
        lon: float,
        public_lat: float,
        public_lon: float,
        territory_id: UUID,
        now: datetime,
        actor_id: UUID | None,
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO monitoring.critical_points
                      (id, public_code, location, public_location, territory_id, status,
                       opened_at, last_status_change_at)
                    VALUES (:id, :code, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326),
                            ST_SetSRID(ST_MakePoint(:plon, :plat), 4326), :territory,
                            'CONFIRMED', :now, :now)"""),
            {
                "id": point_id,
                "code": public_code,
                "lat": lat,
                "lon": lon,
                "plat": public_lat,
                "plon": public_lon,
                "territory": territory_id,
                "now": now,
            },
        )
        self._history(point_id, None, CriticalPointStatus.CONFIRMED, now, actor_id, "OPENED")

    def get_for_update(self, point_id: UUID) -> PointState | None:
        row = self._conn.execute(
            text("""SELECT id, public_code, status, recurrence_count, version
                    FROM monitoring.critical_points WHERE id = :id FOR UPDATE"""),
            {"id": point_id},
        ).one_or_none()
        if row is None:
            return None
        return PointState(
            row.id,
            row.public_code,
            CriticalPointStatus(row.status),
            row.recurrence_count,
            row.version,
        )

    def change_status(
        self,
        *,
        point: PointState,
        to_status: CriticalPointStatus,
        recurrence: int,
        now: datetime,
        actor_id: UUID | None,
        reason_code: str | None,
    ) -> int:
        row = self._conn.execute(
            text("""UPDATE monitoring.critical_points
                    SET status = :to, recurrence_count = :rec, last_status_change_at = :now,
                        resolved_at = CASE WHEN :to = 'RESOLVED' THEN :now END,
                        version = version + 1
                    WHERE id = :id AND version = :version
                    RETURNING version"""),
            {
                "to": to_status.value,
                "rec": recurrence,
                "now": now,
                "id": point.id,
                "version": point.version,
            },
        ).one_or_none()
        if row is None:
            raise VersionConflict(
                "El punto cambió mientras lo revisabas. Recarga y vuelve a intentar"
            )
        self._history(point.id, point.status, to_status, now, actor_id, reason_code)
        return int(row.version)

    def nearby(self, lat: float, lon: float, radius_m: float) -> list[NearbyPoint]:
        rows = self._conn.execute(
            text("""SELECT id, public_code, status,
                           ST_Distance(location::geography,
                                       ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography) AS d
                    FROM monitoring.critical_points
                    WHERE ST_DWithin(location::geography,
                                     ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography, :r)
                    ORDER BY d LIMIT 10"""),
            {"lat": lat, "lon": lon, "r": radius_m},
        ).all()
        return [
            NearbyPoint(r.id, r.public_code, CriticalPointStatus(r.status), float(r.d))
            for r in rows
        ]

    def _history(
        self,
        point_id: UUID,
        from_status: CriticalPointStatus | None,
        to_status: CriticalPointStatus,
        now: datetime,
        actor_id: UUID | None,
        reason_code: str | None,
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO monitoring.critical_point_status_history
                      (critical_point_id, from_status, to_status, actor_type, actor_id,
                       reason_code, occurred_at)
                    VALUES (:p, :f, :t, :a, :actor, :reason, :now)"""),
            {
                "p": point_id,
                "f": from_status.value if from_status else None,
                "t": to_status.value,
                "a": "STAFF" if actor_id else "SYSTEM",
                "actor": actor_id,
                "reason": reason_code,
                "now": now,
            },
        )

    def territory_of(self, point_id: UUID) -> UUID | None:
        return self._conn.execute(
            text("SELECT territory_id FROM monitoring.critical_points WHERE id = :id"),
            {"id": point_id},
        ).scalar_one_or_none()

    def add_verification(
        self,
        *,
        verification_id: UUID,
        point_id: UUID,
        intervention_id: UUID | None,
        decision: CleanupDecision,
        evidence: list[UUID],
        notes: str | None,
        actor_id: UUID,
        now: datetime,
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO monitoring.cleanup_verifications
                      (id, critical_point_id, intervention_id, decision, evidence_media_ids,
                       notes, verified_by, verified_at)
                    VALUES (:id, :cp, :iv, :d, :ev, :notes, :by, :now)"""),
            {
                "id": verification_id,
                "cp": point_id,
                "iv": intervention_id,
                "d": decision.value,
                "ev": evidence,
                "notes": notes,
                "by": actor_id,
                "now": now,
            },
        )

    # --- Lecturas del panel -------------------------------------------------------------------

    def admin_list(
        self,
        statuses: list[CriticalPointStatus],
        territory_ids: list[UUID] | None,
        before: tuple[datetime, UUID] | None,
        limit: int,
    ) -> list[PointSummary]:
        """Recientes primero, keyset por (opened_at, id). `territory_ids=None` = sin filtro."""
        rows = self._conn.execute(
            text("""SELECT p.id, p.public_code, p.status, p.recurrence_count, n.name,
                           p.opened_at, p.last_status_change_at,
                           (SELECT count(*) FROM validation.validations v
                             WHERE v.critical_point_id = p.id AND v.kind = 'APPEARS_CLEAN'
                               AND NOT v.flagged
                               AND v.created_at >= p.last_status_change_at) AS signals
                    FROM monitoring.critical_points p
                    JOIN geo.territories n ON n.id = p.territory_id
                    WHERE p.status = ANY(:statuses)
                      AND (CAST(:territories AS uuid[]) IS NULL
                           OR p.territory_id = ANY(CAST(:territories AS uuid[])))
                      AND (CAST(:before_at AS timestamptz) IS NULL
                           OR (p.opened_at, p.id) < (CAST(:before_at AS timestamptz),
                                                      CAST(:before_id AS uuid)))
                    ORDER BY p.opened_at DESC, p.id DESC
                    LIMIT :limit"""),
            {
                "statuses": [s.value for s in statuses],
                "territories": territory_ids,
                "before_at": before[0] if before else None,
                "before_id": before[1] if before else None,
                "limit": limit,
            },
        ).all()
        return [
            PointSummary(
                r.id,
                r.public_code,
                CriticalPointStatus(r.status),
                r.recurrence_count,
                r.name,
                r.opened_at,
                r.last_status_change_at,
                r.signals,
            )
            for r in rows
        ]

    def admin_detail(self, point_id: UUID) -> PointDetail | None:
        row = self._conn.execute(
            text("""SELECT p.id, p.public_code, p.status, p.version, p.recurrence_count,
                           p.territory_id, n.name, ST_Y(p.location) AS lat,
                           ST_X(p.location) AS lon, p.opened_at, p.resolved_at
                    FROM monitoring.critical_points p
                    JOIN geo.territories n ON n.id = p.territory_id
                    WHERE p.id = :id"""),
            {"id": point_id},
        ).one_or_none()
        if row is None:
            return None
        history = self._conn.execute(
            text("""SELECT from_status, to_status, actor_type, reason_code, occurred_at
                    FROM monitoring.critical_point_status_history
                    WHERE critical_point_id = :id ORDER BY occurred_at, id"""),
            {"id": point_id},
        ).all()
        verifications = self._conn.execute(
            text("""SELECT id, decision, intervention_id, evidence_media_ids, notes, verified_at
                    FROM monitoring.cleanup_verifications
                    WHERE critical_point_id = :id ORDER BY verified_at, id"""),
            {"id": point_id},
        ).all()
        return PointDetail(
            id=row.id,
            public_code=row.public_code,
            status=CriticalPointStatus(row.status),
            version=row.version,
            recurrence_count=row.recurrence_count,
            territory_id=row.territory_id,
            neighborhood=row.name,
            lat=row.lat,
            lon=row.lon,
            opened_at=row.opened_at,
            resolved_at=row.resolved_at,
            history=tuple(
                PointHistoryEntry(
                    CriticalPointStatus(h.from_status) if h.from_status else None,
                    CriticalPointStatus(h.to_status),
                    h.actor_type,
                    h.reason_code,
                    h.occurred_at,
                )
                for h in history
            ),
            verifications=tuple(
                Verification(
                    v.id,
                    v.decision,
                    v.intervention_id,
                    tuple(v.evidence_media_ids),
                    v.notes,
                    v.verified_at,
                )
                for v in verifications
            ),
        )

    # --- Lecturas públicas (solo ubicación aproximada y estados proyectados) ------------------

    def public_state(self, point_id: UUID) -> tuple[str, CriticalPointStatus] | None:
        row = self._conn.execute(
            text("SELECT public_code, status FROM monitoring.critical_points WHERE id = :id"),
            {"id": point_id},
        ).one_or_none()
        return (row.public_code, CriticalPointStatus(row.status)) if row else None

    def public_points(
        self,
        *,
        statuses: list[CriticalPointStatus],
        resolved_since: datetime,
        bbox: tuple[float, float, float, float] | None,
        territory_ids: list[UUID] | None,
        point_ids: list[UUID] | None,
        near: tuple[float, float] | None,
        before: tuple[datetime, str] | None,
        limit: int,
    ) -> list[PublicPoint]:
        """Los resueltos solo se muestran durante un tiempo (API_DESIGN §2.3)."""
        rows = self._conn.execute(
            text("""SELECT p.id, p.public_code, p.status, p.recurrence_count,
                           ST_Y(p.public_location) AS lat, ST_X(p.public_location) AS lon,
                           n.name AS neighborhood, p.last_status_change_at AS updated_at,
                           CASE WHEN CAST(:near_lat AS float8) IS NULL THEN NULL
                                ELSE ST_Distance(p.public_location::geography,
                                       ST_SetSRID(ST_MakePoint(CAST(:near_lon AS float8),
                                                  CAST(:near_lat AS float8)), 4326)::geography)
                           END AS d
                    FROM monitoring.critical_points p
                    JOIN geo.territories n ON n.id = p.territory_id
                    WHERE p.status = ANY(:statuses)
                      AND (p.status <> 'RESOLVED' OR p.resolved_at >= :resolved_since)
                      AND (CAST(:min_lon AS float8) IS NULL OR p.public_location &&
                           ST_MakeEnvelope(:min_lon, :min_lat, :max_lon, :max_lat, 4326))
                      AND (CAST(:territories AS uuid[]) IS NULL
                           OR p.territory_id = ANY(CAST(:territories AS uuid[])))
                      AND (CAST(:ids AS uuid[]) IS NULL OR p.id = ANY(CAST(:ids AS uuid[])))
                      AND (CAST(:before_at AS timestamptz) IS NULL
                           OR (p.last_status_change_at, p.public_code)
                              < (CAST(:before_at AS timestamptz), CAST(:before_code AS text)))
                    ORDER BY d ASC NULLS LAST, p.last_status_change_at DESC, p.public_code DESC
                    LIMIT :limit"""),
            {
                "statuses": [s.value for s in statuses],
                "resolved_since": resolved_since,
                "min_lon": bbox[0] if bbox else None,
                "min_lat": bbox[1] if bbox else None,
                "max_lon": bbox[2] if bbox else None,
                "max_lat": bbox[3] if bbox else None,
                "territories": territory_ids,
                "ids": point_ids,
                "near_lat": near[0] if near else None,
                "near_lon": near[1] if near else None,
                "before_at": before[0] if before else None,
                "before_code": before[1] if before else None,
                "limit": limit,
            },
        ).all()
        return [
            PublicPoint(
                r.id,
                r.public_code,
                CriticalPointStatus(r.status),
                r.recurrence_count,
                r.lat,
                r.lon,
                r.neighborhood,
                r.updated_at,
                None if r.d is None else float(r.d),
            )
            for r in rows
        ]

    def public_detail(self, public_code: str) -> PublicPointDetail | None:
        row = self._conn.execute(
            text("""SELECT p.id, p.public_code, p.status, p.recurrence_count, p.opened_at,
                           ST_Y(p.public_location) AS lat, ST_X(p.public_location) AS lon,
                           n.name AS neighborhood, cm.name AS commune
                    FROM monitoring.critical_points p
                    JOIN geo.territories n ON n.id = p.territory_id
                    JOIN geo.territories cm ON cm.id = n.parent_id
                    WHERE p.public_code = :c"""),
            {"c": public_code},
        ).one_or_none()
        if row is None:
            return None
        history = self._conn.execute(
            text("""SELECT to_status, reason_code, occurred_at
                    FROM monitoring.critical_point_status_history
                    WHERE critical_point_id = :id ORDER BY occurred_at, id"""),
            {"id": row.id},
        ).all()
        return PublicPointDetail(
            id=row.id,
            public_code=row.public_code,
            status=CriticalPointStatus(row.status),
            recurrence_count=row.recurrence_count,
            opened_at=row.opened_at,
            lat=row.lat,
            lon=row.lon,
            neighborhood=row.neighborhood,
            commune=row.commune,
            history=tuple(
                (CriticalPointStatus(h.to_status), h.reason_code, h.occurred_at) for h in history
            ),
        )

    def by_code(self, public_code: str) -> tuple[UUID, CriticalPointStatus, datetime | None] | None:
        """(id, estado, resuelto en) de un lugar por su código público."""
        row = self._conn.execute(
            text("""SELECT id, status, resolved_at FROM monitoring.critical_points
                    WHERE public_code = :c"""),
            {"c": public_code},
        ).one_or_none()
        return (row.id, CriticalPointStatus(row.status), row.resolved_at) if row else None
