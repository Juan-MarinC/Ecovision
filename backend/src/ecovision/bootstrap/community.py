"""Cableado de las validaciones ciudadanas: el objetivo vive en reports o en monitoring, y la
foto pasa por la tubería común de media (RN-17)."""

import hashlib
import hmac
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Connection, Engine

from ecovision.bootstrap.public_map import RESOLVED_VISIBLE
from ecovision.bootstrap.reports import PrivatePhotoStore
from ecovision.modules.monitoring.domain.model import CriticalPointStatus
from ecovision.modules.monitoring.infrastructure.postgres import PostgresCriticalPointRepository
from ecovision.modules.reports.domain.model import (
    PUBLIC_PENDING,
    IdempotencyConflict,
    normalize_public_code,
)
from ecovision.modules.reports.infrastructure.postgres import (
    PostgresReportRepository,
    SqlIdempotencyStore,
)
from ecovision.modules.validation.application.use_cases import SubmitValidation, Target
from ecovision.modules.validation.domain.model import TargetType, ValidationKind
from ecovision.modules.validation.infrastructure.postgres import PostgresValidationRepository
from ecovision.shared.anti_abuse import VALIDATION_PER_IP, enforce
from ecovision.shared.infrastructure.pseudonymize import pseudonymize
from ecovision.shared.infrastructure.rate_counter_sql import SqlRateCounter
from ecovision.shared.infrastructure.s3_storage import S3Storage
from ecovision.shared.kernel import Clock, SystemClock

VALIDATION_IDEMPOTENCY_SCOPE = "validation"


@dataclass
class PublicTargets:
    """RN-16: solo se valida lo que el público ve en el mapa y no está cerrado."""

    conn: Connection
    clock: Clock

    def find(self, target_type: TargetType, public_code: str) -> Target | None:
        if target_type is TargetType.REPORT:
            view = PostgresReportRepository(self.conn).reporter_view(
                normalize_public_code(public_code)
            )
            return Target(target_type, view.id, view.status in PUBLIC_PENDING) if view else None
        point = PostgresCriticalPointRepository(self.conn).by_code(public_code.strip().upper())
        if point is None:
            return None
        point_id, status, resolved_at = point
        visible = status is not CriticalPointStatus.RESOLVED or (
            resolved_at is not None and resolved_at >= self.clock.now() - RESOLVED_VISIBLE
        )
        return Target(target_type, point_id, visible)


@dataclass
class SqlValidationGateway:
    engine: Engine
    storage: S3Storage
    salt: bytes
    bucket: str
    clock: Clock = SystemClock()

    def submit(
        self,
        target_type: TargetType,
        code: str,
        kind: ValidationKind,
        *,
        photo: bytes | None,
        device_id: str,
        ip: str | None,
        idempotency_key: UUID | None = None,
    ) -> UUID:
        ip_hash = pseudonymize(ip, self.salt)
        if ip_hash is not None:  # sin IP conocida no se comparte un contador (ver ARCHITECTURE)
            with self.engine.begin() as conn:  # el intento cuenta aunque el envío falle
                enforce(SqlRateCounter(conn), VALIDATION_PER_IP, ip_hash.hex(), self.clock.now())
        device_hash = pseudonymize(device_id, self.salt)
        with self.engine.begin() as conn:
            keys = SqlIdempotencyStore(conn)
            request_hash = hashlib.sha256(
                "|".join(
                    (
                        target_type.value,
                        code.strip().upper(),
                        kind.value,
                        device_hash.hex() if device_hash else "",
                        hashlib.sha256(photo).hexdigest() if photo is not None else "",
                    )
                ).encode()
            ).digest()
            if idempotency_key is not None:
                previous = keys.get(VALIDATION_IDEMPOTENCY_SCOPE, idempotency_key)
                if previous is not None:  # la respuesta del primer envío se perdió
                    if not hmac.compare_digest(previous.request_hash, request_hash):
                        raise IdempotencyConflict("Esta clave ya se usó con otros datos")
                    return previous.report_id
            validation_id = SubmitValidation(
                PublicTargets(conn, self.clock),
                PostgresValidationRepository(conn),
                PrivatePhotoStore(conn, self.storage, self.bucket, self.clock, analyze=True),
                self.clock,
            ).execute(
                target_type,
                code,
                kind,
                photo=photo,
                device_hash=device_hash,
                ip_hash=ip_hash,
            )
            if idempotency_key is not None:
                keys.save(
                    VALIDATION_IDEMPOTENCY_SCOPE,
                    idempotency_key,
                    request_hash,
                    validation_id,
                    self.clock.now(),
                )
            return validation_id
