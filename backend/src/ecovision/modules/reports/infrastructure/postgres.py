from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.modules.reports.application.ports import (
    AdminHistoryEntry,
    AdminPhoto,
    AdminReport,
    AdminReportSummary,
    Category,
    DecisionRecord,
    HistoryEntry,
    IdempotentResult,
    ModerationView,
    NearbyReport,
    NewReport,
    PublicPending,
    PublicReportRecord,
    ReporterView,
)
from ecovision.modules.reports.domain.model import (
    PUBLIC_PENDING,
    SPECIAL_CATEGORY,
    TERMINAL,
    ReportStatus,
)
from ecovision.shared.kernel import VersionConflict

IDEMPOTENCY_TTL = timedelta(hours=24)  # [H] RN-05


class SqlCategoryCatalog:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def active(self) -> list[Category]:
        rows = self._conn.execute(
            text("""
            SELECT code, name_es, help_es, icon, handling = 'SPECIAL' AS special,
                   safety_warning_es, emergency_notice_es
            FROM reports.waste_categories WHERE active ORDER BY sort_order""")
        ).all()
        return [Category(*r) for r in rows]


class SqlIdempotencyStore:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def get(self, scope: str, key: UUID) -> IdempotentResult | None:
        row = self._conn.execute(
            text("""SELECT request_hash, resource_id FROM shared.idempotency_keys
                    WHERE scope = :s AND key = :k AND expires_at > now()"""),
            {"s": scope, "k": key},
        ).one_or_none()
        return IdempotentResult(bytes(row[0]), row[1]) if row else None

    def save(
        self, scope: str, key: UUID, request_hash: bytes, report_id: UUID, now: datetime
    ) -> None:
        # Una clave vencida se puede reutilizar: se sustituye.
        self._conn.execute(
            text("""INSERT INTO shared.idempotency_keys
                      (scope, key, request_hash, resource_id, response_status, created_at,
                       expires_at)
                    VALUES (:s, :k, :h, :r, 201, :now, :exp)
                    ON CONFLICT (scope, key) DO UPDATE SET
                      request_hash = EXCLUDED.request_hash, resource_id = EXCLUDED.resource_id,
                      created_at = EXCLUDED.created_at, expires_at = EXCLUDED.expires_at
                    WHERE shared.idempotency_keys.expires_at <= EXCLUDED.created_at"""),
            {
                "s": scope,
                "k": key,
                "h": request_hash,
                "r": report_id,
                "now": now,
                "exp": now + IDEMPOTENCY_TTL,
            },
        )


class PostgresReportRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def code_exists(self, public_code: str) -> bool:
        return bool(
            self._conn.execute(
                text("SELECT EXISTS (SELECT 1 FROM reports.reports WHERE public_code = :c)"),
                {"c": public_code},
            ).scalar_one()
        )

    def code_of(self, report_id: UUID) -> str:
        code: str = self._conn.execute(
            text("SELECT public_code FROM reports.reports WHERE id = :id"), {"id": report_id}
        ).scalar_one()
        return code

    def add(self, r: NewReport) -> None:
        self._conn.execute(
            text("""INSERT INTO reports.reports
                      (id, public_code, category_code, special_subtype, description, location,
                       location_source, location_accuracy_m, public_location, territory_id,
                       status, reporter_token_hash, device_hash, ip_hash,
                       ai_training_consent_at, submitted_at, updated_at)
                    VALUES (:id, :code, :cat, :sub, :descr,
                            ST_SetSRID(ST_MakePoint(:lon, :lat), 4326), :src, :acc,
                            ST_SetSRID(ST_MakePoint(:plon, :plat), 4326), :territory,
                            'RECEIVED', :token, :device, :ip, :consent, :now, :now)"""),
            {
                "id": r.id,
                "code": r.public_code,
                "cat": r.category_code,
                "sub": r.special_subtype.value if r.special_subtype else None,
                "descr": r.description,
                "lat": r.lat,
                "lon": r.lon,
                "src": r.location_source.value,
                "acc": r.location_accuracy_m,
                "plat": r.place.public_lat,
                "plon": r.place.public_lon,
                "territory": r.place.territory_id,
                "token": r.reporter_token_hash,
                "device": r.device_hash,
                "ip": r.ip_hash,
                "consent": r.submitted_at if r.ai_training_consent else None,
                "now": r.submitted_at,
            },
        )
        self._link_photo(r.id, r.photo_media_id, "PRIMARY", r.submitted_at)
        self._history(r.id, None, ReportStatus.RECEIVED, r.submitted_at)

    def public_view(self, public_code: str) -> PublicReportRecord | None:
        row = self._conn.execute(
            text("""SELECT r.id, r.public_code, c.name_es, r.status, r.submitted_at,
                           n.name AS neighborhood, cm.name AS commune,
                           ST_Y(r.public_location) AS lat, ST_X(r.public_location) AS lon,
                           r.info_request_message, r.critical_point_id,
                           dp.public_code AS merged_into
                    FROM reports.reports r
                    JOIN reports.waste_categories c ON c.code = r.category_code
                    JOIN geo.territories n ON n.id = r.territory_id
                    JOIN geo.territories cm ON cm.id = n.parent_id
                    LEFT JOIN reports.reports d ON d.id = r.duplicate_of_id
                    -- Se publica el código del LUGAR, nunca el de seguimiento de otra persona.
                    LEFT JOIN monitoring.critical_points dp ON dp.id = d.critical_point_id
                    WHERE r.public_code = :c"""),
            {"c": public_code},
        ).one_or_none()
        if row is None:
            return None
        history = self._conn.execute(
            text("""SELECT to_status, occurred_at FROM reports.report_status_history
                    WHERE report_id = :id ORDER BY occurred_at, id"""),
            {"id": row.id},
        ).all()
        return PublicReportRecord(
            public_code=row.public_code,
            category_name=row.name_es,
            status=ReportStatus(row.status),
            submitted_at=row.submitted_at,
            neighborhood=row.neighborhood,
            commune=row.commune,
            public_lat=row.lat,
            public_lon=row.lon,
            info_request=row.info_request_message,
            history=tuple(HistoryEntry(ReportStatus(h.to_status), h.occurred_at) for h in history),
            critical_point_id=row.critical_point_id,
            merged_into=row.merged_into,
            report_id=row.id,
        )

    def reporter_view(self, public_code: str) -> ReporterView | None:
        row = self._conn.execute(
            text("""SELECT r.id, r.status, r.reporter_token_hash,
                           (SELECT count(*) FROM reports.report_media m
                             WHERE m.report_id = r.id) AS photos
                    FROM reports.reports r WHERE r.public_code = :c
                    FOR UPDATE OF r"""),
            {"c": public_code},
        ).one_or_none()
        if row is None:
            return None
        return ReporterView(
            row.id, ReportStatus(row.status), bytes(row.reporter_token_hash), row.photos
        )

    def add_reporter_photo(
        self, report_id: UUID, media_id: UUID, reopen: bool, now: datetime
    ) -> None:
        self._link_photo(report_id, media_id, "ADDITIONAL", now)
        self._conn.execute(
            text("""UPDATE reports.reports SET updated_at = :now, version = version + 1,
                      status = CASE WHEN :reopen THEN 'UNDER_REVIEW' ELSE status END
                    WHERE id = :id"""),
            {"now": now, "reopen": reopen, "id": report_id},
        )
        if reopen:
            self._history(
                report_id,
                ReportStatus.NEEDS_INFO,
                ReportStatus.UNDER_REVIEW,
                now,
                actor_type="REPORTER",
            )

    def _link_photo(self, report_id: UUID, media_id: UUID, role: str, now: datetime) -> None:
        self._conn.execute(
            text("""INSERT INTO reports.report_media (report_id, media_id, role, added_by,
                                                      added_at)
                    VALUES (:r, :m, :role, 'REPORTER', :now)"""),
            {"r": report_id, "m": media_id, "role": role, "now": now},
        )

    def _history(
        self,
        report_id: UUID,
        from_status: ReportStatus | None,
        to_status: ReportStatus,
        now: datetime,
        actor_type: str = "REPORTER",
        actor_id: UUID | None = None,
        reason_code: str | None = None,
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO reports.report_status_history
                      (report_id, from_status, to_status, actor_type, actor_id, reason_code,
                       occurred_at)
                    VALUES (:r, :f, :t, :a, :actor, :reason, :now)"""),
            {
                "r": report_id,
                "f": from_status.value if from_status else None,
                "t": to_status.value,
                "a": actor_type,
                "actor": actor_id,
                "reason": reason_code,
                "now": now,
            },
        )

    # --- Moderación ---------------------------------------------------------------------------

    def moderation_view(self, report_id: UUID) -> ModerationView | None:
        row = self._conn.execute(
            text("""SELECT id, public_code, status, version, territory_id,
                           ST_Y(location) AS lat, ST_X(location) AS lon,
                           ST_Y(public_location) AS plat, ST_X(public_location) AS plon
                    FROM reports.reports WHERE id = :id FOR UPDATE"""),
            {"id": report_id},
        ).one_or_none()
        if row is None:
            return None
        return ModerationView(
            row.id,
            row.public_code,
            ReportStatus(row.status),
            row.version,
            row.territory_id,
            row.lat,
            row.lon,
            row.plat,
            row.plon,
        )

    def duplicate_root(self, report_id: UUID) -> tuple[UUID, ReportStatus] | None:
        row = self._conn.execute(
            text("""WITH RECURSIVE chain(id, status, next_id, depth) AS (
                      SELECT id, status, duplicate_of_id, 0 FROM reports.reports WHERE id = :id
                      UNION ALL
                      SELECT r.id, r.status, r.duplicate_of_id, c.depth + 1
                      FROM reports.reports r JOIN chain c ON r.id = c.next_id
                      WHERE c.depth < 50
                    )
                    SELECT id, status FROM chain WHERE next_id IS NULL"""),
            {"id": report_id},
        ).one_or_none()
        return (row.id, ReportStatus(row.status)) if row else None

    def apply_decision(self, d: DecisionRecord) -> int:
        row = self._conn.execute(
            text("""UPDATE reports.reports
                    SET status = :to,
                        critical_point_id = COALESCE(:cp, critical_point_id),
                        duplicate_of_id = COALESCE(:dup, duplicate_of_id),
                        info_request_message = CASE WHEN :to = 'NEEDS_INFO' THEN :msg
                                                    ELSE info_request_message END,
                        updated_at = :now, version = version + 1
                    WHERE id = :id AND version = :version
                    RETURNING version"""),
            {
                "to": d.to_status.value,
                "cp": d.critical_point_id,
                "dup": d.duplicate_of,
                "msg": d.info_message,
                "now": d.now,
                "id": d.report_id,
                "version": d.expected_version,
            },
        ).one_or_none()
        if row is None:
            raise VersionConflict("Otro moderador cambió este reporte. Recarga y vuelve a intentar")
        self._history(
            d.report_id,
            d.from_status,
            d.to_status,
            d.now,
            actor_type="STAFF",
            actor_id=d.actor_id,
            reason_code=d.reason_code,
        )
        return int(row.version)

    def admin_list(
        self,
        statuses: list[ReportStatus],
        territory_ids: list[UUID] | None,
        before: tuple[bool, datetime, UUID] | None,
        limit: int,
    ) -> list[AdminReportSummary]:
        """Cola de moderación: residuos especiales primero (RN-29) y luego los recientes,
        paginada por keyset (especial, submitted_at, id). `territory_ids=None` = sin filtro
        territorial (administrador global)."""
        rows = self._conn.execute(
            text("""SELECT r.id, r.public_code, c.name_es, r.status, r.submitted_at,
                           n.name AS neighborhood, r.category_code = :special AS special,
                           (SELECT count(*) FROM reports.report_media m
                             WHERE m.report_id = r.id) AS photos
                    FROM reports.reports r
                    JOIN reports.waste_categories c ON c.code = r.category_code
                    JOIN geo.territories n ON n.id = r.territory_id
                    WHERE r.status = ANY(:statuses)
                      AND (CAST(:territories AS uuid[]) IS NULL
                           OR r.territory_id = ANY(CAST(:territories AS uuid[])))
                      AND (CAST(:before_at AS timestamptz) IS NULL
                           OR (r.category_code = :special, r.submitted_at, r.id)
                              < (CAST(:before_special AS boolean),
                                 CAST(:before_at AS timestamptz), CAST(:before_id AS uuid)))
                    ORDER BY r.category_code = :special DESC, r.submitted_at DESC, r.id DESC
                    LIMIT :limit"""),
            {
                "statuses": [s.value for s in statuses],
                "territories": territory_ids,
                "special": SPECIAL_CATEGORY,
                "before_special": before[0] if before else None,
                "before_at": before[1] if before else None,
                "before_id": before[2] if before else None,
                "limit": limit,
            },
        ).all()
        return [
            AdminReportSummary(
                r.id,
                r.public_code,
                r.name_es,
                ReportStatus(r.status),
                r.submitted_at,
                r.neighborhood,
                r.photos,
                r.special,
            )
            for r in rows
        ]

    def admin_detail(self, report_id: UUID) -> AdminReport | None:
        row = self._conn.execute(
            text("""SELECT r.id, r.public_code, r.category_code, c.name_es, r.special_subtype,
                           r.description, r.status, r.version, r.submitted_at, r.territory_id,
                           n.name AS neighborhood, ST_Y(r.location) AS lat,
                           ST_X(r.location) AS lon, r.location_source, r.location_accuracy_m,
                           r.critical_point_id, d.public_code AS dup_code,
                           r.info_request_message
                    FROM reports.reports r
                    JOIN reports.waste_categories c ON c.code = r.category_code
                    JOIN geo.territories n ON n.id = r.territory_id
                    LEFT JOIN reports.reports d ON d.id = r.duplicate_of_id
                    WHERE r.id = :id"""),
            {"id": report_id},
        ).one_or_none()
        if row is None:
            return None
        photos = self._conn.execute(
            text("""SELECT o.id, o.bucket, o.object_key, o.mime_type, o.moderation_status
                    FROM reports.report_media m JOIN media.media_objects o ON o.id = m.media_id
                    WHERE m.report_id = :id ORDER BY m.added_at"""),
            {"id": report_id},
        ).all()
        history = self._conn.execute(
            text("""SELECT from_status, to_status, actor_type, reason_code, occurred_at
                    FROM reports.report_status_history WHERE report_id = :id
                    ORDER BY occurred_at, id"""),
            {"id": report_id},
        ).all()
        return AdminReport(
            id=row.id,
            public_code=row.public_code,
            category_code=row.category_code,
            category_name=row.name_es,
            special_subtype=row.special_subtype,
            description=row.description,
            status=ReportStatus(row.status),
            version=row.version,
            submitted_at=row.submitted_at,
            territory_id=row.territory_id,
            neighborhood=row.neighborhood,
            lat=row.lat,
            lon=row.lon,
            location_source=row.location_source,
            location_accuracy_m=row.location_accuracy_m,
            critical_point_id=row.critical_point_id,
            duplicate_of_code=row.dup_code,
            info_request=row.info_request_message,
            photos=tuple(
                AdminPhoto(p.id, p.bucket, p.object_key, p.mime_type, p.moderation_status)
                for p in photos
            ),
            history=tuple(
                AdminHistoryEntry(
                    ReportStatus(h.from_status) if h.from_status else None,
                    ReportStatus(h.to_status),
                    h.actor_type,
                    h.reason_code,
                    h.occurred_at,
                )
                for h in history
            ),
        )

    def nearby_open(
        self, lat: float, lon: float, radius_m: float, since: datetime, exclude: UUID
    ) -> list[NearbyReport]:
        """RN-09: candidatos a duplicado (no rechazados ni unidos, cercanos y recientes)."""
        rows = self._conn.execute(
            text("""SELECT id, public_code, status, submitted_at,
                           ST_Distance(location::geography,
                                       ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography) AS d
                    FROM reports.reports
                    WHERE id <> :exclude AND submitted_at >= :since
                      AND status <> ALL(:closed)
                      AND ST_DWithin(location::geography,
                                     ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography, :r)
                    ORDER BY d LIMIT 10"""),
            {
                "lat": lat,
                "lon": lon,
                "r": radius_m,
                "since": since,
                "exclude": exclude,
                "closed": [s.value for s in TERMINAL if s is not ReportStatus.ACCEPTED],
            },
        ).all()
        return [
            NearbyReport(r.id, r.public_code, ReportStatus(r.status), r.submitted_at, float(r.d))
            for r in rows
        ]

    def territory_of(self, report_id: UUID) -> UUID | None:
        return self._conn.execute(
            text("SELECT territory_id FROM reports.reports WHERE id = :id"), {"id": report_id}
        ).scalar_one_or_none()

    def linked_to_point(self, point_id: UUID) -> list[tuple[UUID, str, datetime]]:
        """Reportes aceptados que alimentan un punto crítico: (id, código, enviado)."""
        rows = self._conn.execute(
            text("""SELECT id, public_code, submitted_at FROM reports.reports
                    WHERE critical_point_id = :cp ORDER BY submitted_at, id"""),
            {"cp": point_id},
        ).all()
        return [(r.id, r.public_code, r.submitted_at) for r in rows]

    # --- Lecturas públicas del mapa (RN-31: pendientes en amarillo, sin fotos) ---------------

    def public_pending(
        self,
        *,
        category: str | None,
        bbox: tuple[float, float, float, float] | None,
        territory_ids: list[UUID] | None,
        near: tuple[float, float] | None,
        before: tuple[datetime, str] | None,
        limit: int,
    ) -> list[PublicPending]:
        rows = self._conn.execute(
            text("""SELECT r.public_code, r.category_code, c.name_es,
                           ST_Y(r.public_location) AS lat, ST_X(r.public_location) AS lon,
                           n.name AS neighborhood, r.updated_at,
                           CASE WHEN CAST(:near_lat AS float8) IS NULL THEN NULL
                                ELSE ST_Distance(r.public_location::geography,
                                       ST_SetSRID(ST_MakePoint(CAST(:near_lon AS float8),
                                                  CAST(:near_lat AS float8)), 4326)::geography)
                           END AS d
                    FROM reports.reports r
                    JOIN reports.waste_categories c ON c.code = r.category_code
                    JOIN geo.territories n ON n.id = r.territory_id
                    WHERE r.status = ANY(:pending)
                      AND (CAST(:category AS text) IS NULL OR r.category_code = :category)
                      AND (CAST(:min_lon AS float8) IS NULL OR r.public_location &&
                           ST_MakeEnvelope(:min_lon, :min_lat, :max_lon, :max_lat, 4326))
                      AND (CAST(:territories AS uuid[]) IS NULL
                           OR r.territory_id = ANY(CAST(:territories AS uuid[])))
                      AND (CAST(:before_at AS timestamptz) IS NULL
                           OR (r.updated_at, r.public_code)
                              < (CAST(:before_at AS timestamptz), CAST(:before_code AS text)))
                    ORDER BY d ASC NULLS LAST, r.updated_at DESC, r.public_code DESC
                    LIMIT :limit"""),
            {
                "pending": [s.value for s in PUBLIC_PENDING],
                "category": category,
                "min_lon": bbox[0] if bbox else None,
                "min_lat": bbox[1] if bbox else None,
                "max_lon": bbox[2] if bbox else None,
                "max_lat": bbox[3] if bbox else None,
                "territories": territory_ids,
                "near_lat": near[0] if near else None,
                "near_lon": near[1] if near else None,
                "before_at": before[0] if before else None,
                "before_code": before[1] if before else None,
                "limit": limit,
            },
        ).all()
        return [
            PublicPending(
                r.public_code,
                r.category_code,
                r.name_es,
                r.lat,
                r.lon,
                r.neighborhood,
                r.updated_at,
                None if r.d is None else float(r.d),
            )
            for r in rows
        ]

    def point_categories(self, point_ids: list[UUID]) -> dict[UUID, tuple[str, str]]:
        """Categoría de cada punto = la de su primer reporte aceptado: (código, nombre)."""
        rows = self._conn.execute(
            text("""SELECT DISTINCT ON (r.critical_point_id) r.critical_point_id,
                           r.category_code, c.name_es
                    FROM reports.reports r
                    JOIN reports.waste_categories c ON c.code = r.category_code
                    WHERE r.critical_point_id = ANY(:ids)
                    ORDER BY r.critical_point_id, r.submitted_at, r.id"""),
            {"ids": point_ids},
        ).all()
        return {r.critical_point_id: (r.category_code, r.name_es) for r in rows}

    def points_in_category(self, category: str) -> list[UUID]:
        """Puntos cuya categoría (la de su primer reporte aceptado) es la dada."""
        return list(
            self._conn.execute(
                text("""SELECT critical_point_id FROM (
                          SELECT DISTINCT ON (critical_point_id) critical_point_id, category_code
                          FROM reports.reports WHERE critical_point_id IS NOT NULL
                          ORDER BY critical_point_id, submitted_at, id) first
                        WHERE category_code = :c"""),
                {"c": category},
            ).scalars()
        )

    def photo_ids(self, report_ids: list[UUID]) -> list[UUID]:
        """Fotos (originales) de los reportes dados, en orden de llegada."""
        return list(
            self._conn.execute(
                text("""SELECT media_id FROM reports.report_media
                        WHERE report_id = ANY(:ids) ORDER BY added_at, media_id"""),
                {"ids": report_ids},
            ).scalars()
        )

    def territory_of_media(self, media_id: UUID) -> UUID | None:
        return self._conn.execute(
            text("""SELECT r.territory_id FROM reports.report_media m
                    JOIN reports.reports r ON r.id = m.report_id WHERE m.media_id = :m"""),
            {"m": media_id},
        ).scalar_one_or_none()
