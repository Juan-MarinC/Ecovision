"""Aportes ciudadanos "sigue ahí", "parece limpio" o foto reciente (API_DESIGN §2.4), sin cuenta."""

from typing import Annotated, Protocol
from uuid import UUID

from fastapi import APIRouter, File, Form, Header, Request, UploadFile, status
from pydantic import BaseModel

from ecovision.modules.validation.domain.model import TargetType, ValidationKind

# Se lee como máximo esto de la foto; el saneado rechaza lo que supere su propio límite.
MAX_UPLOAD_BYTES = 10 * 1024 * 1024 + 1
THANKS = "Gracias. Tu confirmación ayuda a revisar este lugar."


class ValidationGateway(Protocol):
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
    ) -> UUID: ...


class SubmittedOut(BaseModel):
    id: UUID
    message: str


def build_router(gateway: ValidationGateway) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["community"])

    def _submit(
        request: Request,
        target_type: TargetType,
        code: str,
        kind: ValidationKind,
        device_id: str,
        photo: UploadFile | None,
        idempotency_key: UUID | None,
    ) -> SubmittedOut:
        new_id = gateway.submit(
            target_type,
            code,
            kind,
            photo=photo.file.read(MAX_UPLOAD_BYTES) if photo else None,
            device_id=device_id,
            ip=request.client.host if request.client else None,
            idempotency_key=idempotency_key,
        )
        return SubmittedOut(id=new_id, message=THANKS)

    # Idempotency-Key opcional: un reintento con la misma clave devuelve el mismo aporte.
    @router.post(
        "/reports/{code}/validations",
        response_model=SubmittedOut,
        status_code=status.HTTP_201_CREATED,
    )
    def validate_report(
        request: Request,
        code: str,
        kind: Annotated[ValidationKind, Form()],
        device_id: Annotated[str, Form(min_length=8, max_length=100)],
        photo: Annotated[UploadFile | None, File()] = None,
        idempotency_key: Annotated[UUID | None, Header()] = None,
    ) -> SubmittedOut:
        return _submit(request, TargetType.REPORT, code, kind, device_id, photo, idempotency_key)

    @router.post(
        "/critical-points/{code}/validations",
        response_model=SubmittedOut,
        status_code=status.HTTP_201_CREATED,
    )
    def validate_place(
        request: Request,
        code: str,
        kind: Annotated[ValidationKind, Form()],
        device_id: Annotated[str, Form(min_length=8, max_length=100)],
        photo: Annotated[UploadFile | None, File()] = None,
        idempotency_key: Annotated[UUID | None, Header()] = None,
    ) -> SubmittedOut:
        return _submit(
            request, TargetType.CRITICAL_POINT, code, kind, device_id, photo, idempotency_key
        )

    return router
