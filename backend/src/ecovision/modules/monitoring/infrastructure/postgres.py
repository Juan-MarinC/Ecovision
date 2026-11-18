from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.modules.monitoring.application.use_cases import NearbyPoint, PointState
from ecovision.modules.monitoring.domain.model import CriticalPointStatus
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
