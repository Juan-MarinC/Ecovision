import hashlib
from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.modules.validation.application.use_cases import NewValidation, Summary
from ecovision.modules.validation.domain.model import TargetType, ValidationKind


class PostgresValidationRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def lock_subject(self, device_hash: bytes, target_id: UUID) -> None:
        # Clave estable de 64 bits; el bloqueo se libera al terminar la transacción.
        digest = hashlib.sha256(device_hash + target_id.bytes).digest()
        key = int.from_bytes(digest[:8], "big", signed=True)
        self._conn.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": key})

    def exists_since(
        self, device_hash: bytes, target_id: UUID, kind: ValidationKind, since: datetime
    ) -> bool:
        return bool(
            self._conn.execute(
                text("""SELECT EXISTS (
                          SELECT 1 FROM validation.validations
                          WHERE device_hash = :d AND kind = :k AND created_at >= :since
                            AND (report_id = :t OR critical_point_id = :t))"""),
                {"d": device_hash, "k": kind.value, "since": since, "t": target_id},
            ).scalar_one()
        )

    def add(self, v: NewValidation) -> None:
        is_report = v.target.type is TargetType.REPORT
        self._conn.execute(
            text("""INSERT INTO validation.validations
                      (id, target_type, report_id, critical_point_id, kind, media_id,
                       device_hash, ip_hash, created_at)
                    VALUES (:id, :type, :r, :cp, :kind, :media, :d, :ip, :now)"""),
            {
                "id": v.id,
                "type": v.target.type.value,
                "r": v.target.id if is_report else None,
                "cp": None if is_report else v.target.id,
                "kind": v.kind.value,
                "media": v.media_id,
                "d": v.device_hash,
                "ip": v.ip_hash,
                "now": v.created_at,
            },
        )

    # --- Lecturas ---------------------------------------------------------------------------

    def summary(self, target_id: UUID) -> Summary:
        """Recuento de aportes no marcados como abuso. Nunca expone quién los hizo. Los UUIDv7
        no se repiten entre tablas, así que basta mirar ambas columnas."""
        row = self._conn.execute(
            text("""SELECT count(*) FILTER (WHERE kind = 'STILL_PRESENT') AS still,
                           count(*) FILTER (WHERE kind = 'APPEARS_CLEAN') AS clean,
                           count(media_id) AS photos, max(created_at) AS last_at
                    FROM validation.validations
                    WHERE (report_id = :t OR critical_point_id = :t) AND NOT flagged"""),
            {"t": target_id},
        ).one()
        return Summary(int(row.still), int(row.clean), int(row.photos), row.last_at)

    def validated_codes_since(self, since: datetime) -> set[str]:
        """Códigos públicos (reportes y lugares) con algún aporte reciente."""
        return set(
            self._conn.execute(
                text("""SELECT DISTINCT COALESCE(r.public_code, p.public_code)
                        FROM validation.validations v
                        LEFT JOIN reports.reports r ON r.id = v.report_id
                        LEFT JOIN monitoring.critical_points p ON p.id = v.critical_point_id
                        WHERE v.created_at >= :since AND NOT v.flagged"""),
                {"since": since},
            ).scalars()
        )
