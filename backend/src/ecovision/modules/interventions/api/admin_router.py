"""Intervenciones mínimas (API_DESIGN §3.5): registrar, iniciar, fotos, completar y cancelar.

La sesión llega como dependencia opaca desde el composition root."""

from collections.abc import Callable
from datetime import date
from typing import Annotated, Any, Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from pydantic import BaseModel, Field

from ecovision.modules.interventions.domain.model import (
    InterventionAction,
    InterventionStatus,
    Phase,
)

# Se lee como máximo esto de la foto; el saneado rechaza lo que supere su propio límite.
MAX_UPLOAD_BYTES = 10 * 1024 * 1024 + 1


class InterventionsGateway(Protocol):
    def register_intervention(
        self,
        session: Any,
        *,
        point_id: UUID,
        organization_id: UUID | None,
        responsible_name: str | None,
        planned_date: date | None,
        observations: str | None,
    ) -> UUID: ...

    def change_intervention(
        self,
        session: Any,
        intervention_id: UUID,
        action: InterventionAction,
        *,
        observations: str | None = None,
        reason: str | None = None,
    ) -> tuple[InterventionStatus, int]: ...

    def add_intervention_photo(
        self, session: Any, intervention_id: UUID, raw: bytes, phase: Phase
    ) -> UUID: ...

    def intervention_photo(
        self, session: Any, intervention_id: UUID, media_id: UUID
    ) -> tuple[bytes, str]: ...


class CreateIn(BaseModel):
    critical_point_id: UUID
    organization_id: UUID | None = None
    responsible_name: str | None = Field(default=None, max_length=400)
    planned_date: date | None = None
    observations: str | None = Field(default=None, max_length=4000)


class CreatedOut(BaseModel):
    id: UUID
    status: InterventionStatus


class CompleteIn(BaseModel):
    observations: str | None = Field(default=None, max_length=4000)


class CancelIn(BaseModel):
    reason: str = Field(min_length=1, max_length=1000)


class StateOut(BaseModel):
    status: InterventionStatus
    version: int


class PhotoOut(BaseModel):
    id: UUID
    phase: Phase


def build_admin_router(gateway: InterventionsGateway, auth: Callable[..., Any]) -> APIRouter:
    router = APIRouter(prefix="/api/v1/admin/interventions", tags=["admin-interventions"])
    Session = Annotated[Any, Depends(auth)]

    @router.post("", response_model=CreatedOut, status_code=status.HTTP_201_CREATED)
    def register(session: Session, body: CreateIn) -> CreatedOut:
        """RN-18: solo sobre un lugar con problema confirmado o ya en limpieza."""
        new_id = gateway.register_intervention(
            session,
            point_id=body.critical_point_id,
            organization_id=body.organization_id,
            responsible_name=body.responsible_name,
            planned_date=body.planned_date,
            observations=body.observations,
        )
        return CreatedOut(id=new_id, status=InterventionStatus.PLANNED)

    def _out(result: tuple[InterventionStatus, int]) -> StateOut:
        return StateOut(status=result[0], version=result[1])

    @router.post("/{intervention_id}/start", response_model=StateOut)
    def start(session: Session, intervention_id: UUID) -> StateOut:
        return _out(gateway.change_intervention(session, intervention_id, InterventionAction.START))

    @router.post("/{intervention_id}/complete", response_model=StateOut)
    def complete(session: Session, intervention_id: UUID, body: CompleteIn) -> StateOut:
        """RN-19: exige al menos una foto de después."""
        return _out(
            gateway.change_intervention(
                session,
                intervention_id,
                InterventionAction.COMPLETE,
                observations=body.observations,
            )
        )

    @router.post("/{intervention_id}/cancel", response_model=StateOut)
    def cancel(session: Session, intervention_id: UUID, body: CancelIn) -> StateOut:
        return _out(
            gateway.change_intervention(
                session, intervention_id, InterventionAction.CANCEL, reason=body.reason
            )
        )

    @router.post(
        "/{intervention_id}/media", response_model=PhotoOut, status_code=status.HTTP_201_CREATED
    )
    def add_photo(
        session: Session,
        intervention_id: UUID,
        photo: Annotated[UploadFile, File()],
        phase: Annotated[Phase, Form()],
    ) -> PhotoOut:
        media_id = gateway.add_intervention_photo(
            session, intervention_id, photo.file.read(MAX_UPLOAD_BYTES), phase
        )
        return PhotoOut(id=media_id, phase=phase)

    @router.get("/{intervention_id}/photos/{media_id}")
    def photo(session: Session, intervention_id: UUID, media_id: UUID) -> Response:
        content, mime = gateway.intervention_photo(session, intervention_id, media_id)
        return Response(
            content,
            media_type=mime,
            headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
        )

    return router
