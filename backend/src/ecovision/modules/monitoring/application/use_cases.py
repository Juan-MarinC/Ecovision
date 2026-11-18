import secrets
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from ecovision.modules.monitoring.domain.model import (
    MAX_NOTES,
    CleanupDecision,
    CriticalPointEvent,
    CriticalPointStatus,
    InvalidVerification,
    next_status,
    recurrence_after,
)
from ecovision.shared.audit import AuditLog
from ecovision.shared.kernel import (
    Clock,
    InvalidStatusTransition,
    NotFoundError,
    VersionConflict,
    new_id,
)

_CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


class CriticalPointNotFound(NotFoundError):
    code = "NOT_FOUND"


@dataclass(frozen=True, slots=True)
class PointState:
    id: UUID
    public_code: str
    status: CriticalPointStatus
    recurrence_count: int
    version: int


@dataclass(frozen=True, slots=True)
class NearbyPoint:
    id: UUID
    public_code: str
    status: CriticalPointStatus
    distance_m: float


class CriticalPointRepository(Protocol):
    def code_exists(self, code: str) -> bool: ...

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
    ) -> None: ...

    def get_for_update(self, point_id: UUID) -> PointState | None: ...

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
        """Devuelve la nueva versión; lanza VersionConflict si cambió entre medias."""
        ...

    def nearby(self, lat: float, lon: float, radius_m: float) -> list[NearbyPoint]: ...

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
    ) -> None: ...


class CleanupEvidence(Protocol):
    """Lo que la verificación necesita de interventions (lo adapta el composition root)."""

    def after_photo_ids(self, point_id: UUID) -> set[UUID]: ...

    def point_of(self, intervention_id: UUID) -> UUID | None: ...


def new_point_code() -> str:
    return "PC-" + "".join(secrets.choice(_CROCKFORD) for _ in range(8))


@dataclass
class OpenCriticalPoint:
    """RN-10: un punto crítico solo nace cuando un moderador acepta un reporte."""

    points: CriticalPointRepository
    clock: Clock

    def execute(
        self,
        *,
        lat: float,
        lon: float,
        public_lat: float,
        public_lon: float,
        territory_id: UUID,
        actor_id: UUID | None,
    ) -> UUID:
        point_id = new_id()
        code = next(c for c in iter(new_point_code, None) if not self.points.code_exists(c))
        self.points.add(
            point_id=point_id,
            public_code=code,
            lat=lat,
            lon=lon,
            public_lat=public_lat,
            public_lon=public_lon,
            territory_id=territory_id,
            now=self.clock.now(),
            actor_id=actor_id,
        )
        return point_id


@dataclass
class ApplyPointEvent:
    points: CriticalPointRepository
    clock: Clock

    def execute(
        self,
        point_id: UUID,
        event: CriticalPointEvent,
        *,
        actor_id: UUID | None,
        reason_code: str | None = None,
        expected_version: int | None = None,
    ) -> PointState:
        point = self.points.get_for_update(point_id)
        if point is None:
            raise CriticalPointNotFound("No existe ese punto crítico")
        if expected_version is not None and expected_version != point.version:
            raise VersionConflict(
                "El punto cambió mientras lo revisabas. Recarga y vuelve a intentar"
            )
        status = next_status(point.status, event)
        recurrence = recurrence_after(point.recurrence_count, event)
        version = self.points.change_status(
            point=point,
            to_status=status,
            recurrence=recurrence,
            now=self.clock.now(),
            actor_id=actor_id,
            reason_code=reason_code,
        )
        return PointState(point.id, point.public_code, status, recurrence, version)


@dataclass
class EnsureLinkable:
    """Vincular un reporte a un punto solucionado no se permite: se debe reabrir (RN-11)."""

    points: CriticalPointRepository

    def execute(self, point_id: UUID) -> None:
        point = self.points.get_for_update(point_id)
        if point is None:
            raise CriticalPointNotFound("No existe ese punto crítico")
        if point.status is CriticalPointStatus.RESOLVED:
            raise InvalidStatusTransition(
                "Ese punto ya está solucionado: elige reabrirlo si el problema volvió"
            )


@dataclass
class VerifyCleanup:
    """RN-12: solo un moderador o admin resuelve un punto, con fotos "después" como evidencia.
    Rechazar la limpieza devuelve el punto a "Problema confirmado"."""

    points: CriticalPointRepository
    evidence: CleanupEvidence
    audit: AuditLog
    clock: Clock

    def execute(
        self,
        point_id: UUID,
        decision: CleanupDecision,
        *,
        evidence: list[UUID],
        intervention_id: UUID | None,
        notes: str | None,
        actor_id: UUID,
        expected_version: int,
    ) -> PointState:
        point = self.points.get_for_update(point_id)
        if point is None:
            raise CriticalPointNotFound("No existe ese punto crítico")
        if expected_version != point.version:
            raise VersionConflict(
                "El punto cambió mientras lo revisabas. Recarga y vuelve a intentar"
            )
        approved = decision is CleanupDecision.APPROVED
        event = (
            CriticalPointEvent.CLEANUP_APPROVED if approved else CriticalPointEvent.CLEANUP_REJECTED
        )
        status = next_status(point.status, event)
        text = (notes or "").strip() or None
        if text and len(text) > MAX_NOTES:
            raise InvalidVerification(f"Las notas admiten como máximo {MAX_NOTES} caracteres")
        ids = list(dict.fromkeys(evidence))
        if approved and not ids:
            raise InvalidVerification("Para aprobar, elige al menos una foto de después")
        if not approved and text is None:
            raise InvalidVerification("Explica por qué la limpieza no es suficiente")
        if not set(ids) <= self.evidence.after_photo_ids(point.id):
            raise InvalidVerification(
                "La evidencia deben ser fotos de después de las intervenciones de este lugar"
            )
        if intervention_id is not None and self.evidence.point_of(intervention_id) != point.id:
            raise InvalidVerification("Esa intervención no pertenece a este lugar")
        now = self.clock.now()
        verification_id = new_id()
        self.points.add_verification(
            verification_id=verification_id,
            point_id=point.id,
            intervention_id=intervention_id,
            decision=decision,
            evidence=ids,
            notes=text,
            actor_id=actor_id,
            now=now,
        )
        version = self.points.change_status(
            point=point,
            to_status=status,
            recurrence=point.recurrence_count,
            now=now,
            actor_id=actor_id,
            reason_code=event.value,
        )
        self.audit.record(
            action=event.value,
            actor_type="STAFF",
            actor_id=actor_id,
            resource_type="critical_point",
            resource_id=point.id,
            after={"verification_id": str(verification_id), "to": status.value},
        )
        return PointState(point.id, point.public_code, status, point.recurrence_count, version)
