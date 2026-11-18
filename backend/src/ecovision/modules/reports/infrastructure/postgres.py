from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.modules.reports.application.ports import (
    Category,
    HistoryEntry,
    IdempotentResult,
    NewReport,
    PublicReportRecord,
    ReporterView,
)
from ecovision.modules.reports.domain.model import ReportStatus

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
                           r.info_request_message
                    FROM reports.reports r
                    JOIN reports.waste_categories c ON c.code = r.category_code
                    JOIN geo.territories n ON n.id = r.territory_id
                    JOIN geo.territories cm ON cm.id = n.parent_id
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
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO reports.report_status_history
                      (report_id, from_status, to_status, actor_type, occurred_at)
                    VALUES (:r, :f, :t, :a, :now)"""),
            {
                "r": report_id,
                "f": from_status.value if from_status else None,
                "t": to_status.value,
                "a": actor_type,
                "now": now,
            },
        )
