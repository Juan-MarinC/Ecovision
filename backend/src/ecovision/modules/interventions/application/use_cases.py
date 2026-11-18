from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol
from uuid import UUID

from ecovision.modules.interventions.domain.model import (
    ACCEPTS_PHOTOS,
    MAX_OBSERVATIONS,
    MAX_RESPONSIBLE,
    POINT_STATUSES_OPEN,
    InterventionAction,
    InterventionNotFound,
    InterventionStatus,
    InvalidIntervention,
    MissingAfterPhoto,
    Phase,
    clean_text,
    next_status,
)
from ecovision.shared.audit import AuditLog
from ecovision.shared.kernel import Clock, InvalidStatusTransition, new_id

MAX_PHOTOS = 10  # [H] por intervención


@dataclass(frozen=True, slots=True)
class InterventionPhoto:
    media_id: UUID
    phase: Phase
    bucket: str
    object_key: str
    mime_type: str
    moderation_status: str  # solo las APPROVED se publican (ADR-0011)


@dataclass(frozen=True, slots=True)
class InterventionView:
    """Lectura para el panel y para la verificación de limpieza."""

    id: UUID
    status: InterventionStatus
    organization_id: UUID | None
    responsible_name: str | None
    planned_date: date | None
    started_at: datetime | None
    completed_at: datetime | None
    observations: str | None
    version: int
    photos: tuple[InterventionPhoto, ...]


@dataclass(frozen=True, slots=True)
class InterventionState:
    id: UUID
    critical_point_id: UUID
    organization_id: UUID | None
    status: InterventionStatus
    version: int


@dataclass(frozen=True, slots=True)
class NewIntervention:
    id: UUID
    critical_point_id: UUID
    organization_id: UUID | None
    responsible_name: str | None
    planned_date: date | None
    observations: str | None
    created_by: UUID
    created_at: datetime


@dataclass(frozen=True, slots=True)
class PublicIntervention:
    status: InterventionStatus
    started_at: datetime | None
    completed_at: datetime | None
    organization: str | None
    photos: tuple[tuple[UUID, Phase], ...]


class InterventionRepository(Protocol):
    def organization_active(self, organization_id: UUID) -> bool: ...

    def add(self, new: NewIntervention) -> None: ...

    def get_for_update(self, intervention_id: UUID) -> InterventionState | None: ...

    def change_status(
        self,
        *,
        state: InterventionState,
        to_status: InterventionStatus,
        now: datetime,
        actor_id: UUID,
        reason: str | None,
        observations: str | None,
    ) -> int:
        """Fija started_at/completed_at según el destino; devuelve la nueva versión."""
        ...

    def others_in_progress(self, point_id: UUID, exclude: UUID) -> int: ...

    def photo_count(self, intervention_id: UUID) -> tuple[int, int]:
        """(total, AFTER)."""
        ...

    def add_photo(
        self, intervention_id: UUID, media_id: UUID, phase: Phase, now: datetime
    ) -> None: ...


class PointGate(Protocol):
    """Lo que interventions necesita de monitoring (lo adapta el composition root)."""

    def status_of(self, point_id: UUID) -> str | None:
        """Estado del punto, bloqueándolo hasta el fin de la transacción."""
        ...

    def start_cleanup(self, point_id: UUID, actor_id: UUID) -> None: ...

    def finish_cleanup(self, point_id: UUID, actor_id: UUID) -> None: ...

    def cancel_cleanup(self, point_id: UUID, actor_id: UUID) -> None: ...


class PhotoStore(Protocol):
    def store(self, raw: bytes) -> UUID: ...


@dataclass
class RegisterIntervention:
    """RN-18: solo sobre un punto confirmado o ya en intervención."""

    repo: InterventionRepository
    points: PointGate
    audit: AuditLog
    clock: Clock

    def execute(
        self,
        *,
        point_id: UUID,
        organization_id: UUID | None,
        responsible_name: str | None,
        planned_date: date | None,
        observations: str | None,
        actor_id: UUID,
    ) -> UUID:
        status = self.points.status_of(point_id)
        if status is None:
            raise InterventionNotFound("No existe ese punto crítico")
        if status not in POINT_STATUSES_OPEN:
            raise InvalidStatusTransition("Este lugar no admite intervenciones en su estado actual")
        name = clean_text(responsible_name, MAX_RESPONSIBLE, "El responsable")
        if organization_id is None and name is None:
            raise InvalidIntervention("Indica la organización o el nombre del responsable")
        if organization_id is not None and not self.repo.organization_active(organization_id):
            raise InvalidIntervention("La organización no existe o está deshabilitada")
        new = NewIntervention(
            id=new_id(),
            critical_point_id=point_id,
            organization_id=organization_id,
            responsible_name=name,
            planned_date=planned_date,
            observations=clean_text(observations, MAX_OBSERVATIONS, "Las observaciones"),
            created_by=actor_id,
            created_at=self.clock.now(),
        )
        self.repo.add(new)
        self.audit.record(
            action="INTERVENTION_CREATED",
            actor_type="STAFF",
            actor_id=actor_id,
            resource_type="intervention",
            resource_id=new.id,
            after={"critical_point_id": str(point_id)},
        )
        return new.id


@dataclass
class ChangeInterventionStatus:
    """Inicia, completa o cancela, y mueve el punto crítico en consecuencia (§3.2)."""

    repo: InterventionRepository
    points: PointGate
    audit: AuditLog
    clock: Clock

    def execute(
        self,
        state: InterventionState,
        action: InterventionAction,
        *,
        actor_id: UUID,
        observations: str | None = None,
        reason: str | None = None,
    ) -> tuple[InterventionStatus, int]:
        to_status = next_status(state.status, action)
        point_status = self.points.status_of(state.critical_point_id)
        if action is InterventionAction.START and point_status not in POINT_STATUSES_OPEN:
            raise InvalidStatusTransition("Este lugar ya no admite intervenciones")
        if action is InterventionAction.COMPLETE and self.repo.photo_count(state.id)[1] == 0:
            raise MissingAfterPhoto("Agrega al menos una foto de cómo quedó el lugar (después)")
        version = self.repo.change_status(
            state=state,
            to_status=to_status,
            now=self.clock.now(),
            actor_id=actor_id,
            reason=clean_text(reason, 500, "El motivo"),
            observations=clean_text(observations, MAX_OBSERVATIONS, "Las observaciones"),
        )
        point = state.critical_point_id
        if action is InterventionAction.START and point_status == "CONFIRMED":
            self.points.start_cleanup(point, actor_id)
        elif (
            state.status is InterventionStatus.IN_PROGRESS
            and point_status == "IN_INTERVENTION"
            and self.repo.others_in_progress(point, state.id) == 0  # [H] paralelas: la última
        ):
            if action is InterventionAction.COMPLETE:
                self.points.finish_cleanup(point, actor_id)
            else:
                self.points.cancel_cleanup(point, actor_id)
        self.audit.record(
            action=f"INTERVENTION_{action.value}",
            actor_type="STAFF",
            actor_id=actor_id,
            resource_type="intervention",
            resource_id=state.id,
            after={"from": state.status.value, "to": to_status.value},
        )
        return to_status, version


@dataclass
class AddInterventionPhoto:
    repo: InterventionRepository
    photos: PhotoStore
    audit: AuditLog
    clock: Clock

    def execute(
        self, state: InterventionState, raw: bytes, phase: Phase, *, actor_id: UUID
    ) -> UUID:
        if state.status not in ACCEPTS_PHOTOS:
            raise InvalidStatusTransition("Esta intervención ya no admite fotos")
        if self.repo.photo_count(state.id)[0] >= MAX_PHOTOS:
            raise InvalidIntervention(f"Una intervención admite como máximo {MAX_PHOTOS} fotos")
        media_id = self.photos.store(raw)
        self.repo.add_photo(state.id, media_id, phase, self.clock.now())
        self.audit.record(
            action="INTERVENTION_PHOTO_ADDED",
            actor_type="STAFF",
            actor_id=actor_id,
            resource_type="intervention",
            resource_id=state.id,
            after={"media_id": str(media_id), "phase": phase.value},
        )
        return media_id
