from datetime import datetime
from typing import Annotated, Protocol
from uuid import UUID

from fastapi import APIRouter, File, Form, Header, Request, UploadFile, status
from pydantic import BaseModel

from ecovision.modules.reports.application.ports import Category, PublicReportRecord
from ecovision.modules.reports.application.use_cases import SubmitReportResult
from ecovision.modules.reports.domain.model import (
    HISTORY_LABELS,
    LocationSource,
    SpecialSubtype,
    public_status,
)

# Se lee como máximo esto de la foto; el saneado rechaza lo que supere su propio límite.
MAX_UPLOAD_BYTES = 10 * 1024 * 1024 + 1


class ReportsGateway(Protocol):
    def categories(self) -> list[Category]: ...

    def submit(
        self,
        *,
        idempotency_key: UUID,
        category_code: str,
        lat: float,
        lon: float,
        location_source: LocationSource,
        location_accuracy_m: float | None,
        description: str | None,
        special_subtype: SpecialSubtype | None,
        ai_training_consent: bool,
        photo: bytes,
        device_id: str | None,
        ip: str | None,
    ) -> tuple[SubmitReportResult, PublicReportRecord]: ...

    def public_report(self, code: str, reporter_token: str | None = None) -> PublicReportRecord: ...

    def add_photo(
        self, code: str, reporter_token: str | None, photo: bytes, ip: str | None
    ) -> None: ...


class CategoryOut(BaseModel):
    code: str
    name: str
    help: str
    icon: str
    handling: str
    safety_warning: str | None
    emergency_notice: str | None
    subtypes: list[str] | None


class StatusOut(BaseModel):
    code: str
    label: str
    color: str


class TerritoryNamesOut(BaseModel):
    neighborhood: str
    commune: str


class SubmitOut(BaseModel):
    public_code: str
    reporter_token: str
    status: StatusOut
    submitted_at: datetime
    territory: TerritoryNamesOut
    lookup_url: str


class HistoryOut(BaseModel):
    at: datetime
    label: str


class PointOut(BaseModel):
    lat: float
    lon: float


class CommunityOut(BaseModel):
    still_present: int
    appears_clean: int
    last_at: datetime | None


class PublicReportOut(BaseModel):
    public_code: str
    category: str
    status: StatusOut
    submitted_at: datetime
    territory: TerritoryNamesOut
    public_location: PointOut
    photos: list[str]
    info_request: str | None
    critical_point_code: str | None
    merged_into: str | None
    validation_summary: CommunityOut | None
    history: list[HistoryOut]


def _status(record: PublicReportRecord) -> StatusOut:
    s = record.point_status or public_status(record.status)
    return StatusOut(code=s.code, label=s.label, color=s.color)


def _public(record: PublicReportRecord) -> PublicReportOut:
    return PublicReportOut(
        public_code=record.public_code,
        category=record.category_name,
        status=_status(record),
        submitted_at=record.submitted_at,
        territory=TerritoryNamesOut(neighborhood=record.neighborhood, commune=record.commune),
        public_location=PointOut(lat=record.public_lat, lon=record.public_lon),
        photos=list(record.photo_urls),
        info_request=record.info_request,
        critical_point_code=record.point_code,
        merged_into=record.merged_into,
        validation_summary=CommunityOut(
            still_present=record.community.still_present,
            appears_clean=record.community.appears_clean,
            last_at=record.community.last_at,
        )
        if record.community
        else None,
        history=[HistoryOut(at=h.at, label=HISTORY_LABELS[h.status]) for h in record.history],
    )


def _read_photo(photo: UploadFile) -> bytes:
    return photo.file.read(MAX_UPLOAD_BYTES)


def build_router(gateway: ReportsGateway) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["reports"])

    @router.get("/categories", response_model=list[CategoryOut])
    def categories() -> list[CategoryOut]:
        """Categorías activas con sus advertencias (RN-27, RN-28) y subtipos (DP-2)."""
        return [
            CategoryOut(
                code=c.code,
                name=c.name,
                help=c.help,
                icon=c.icon,
                handling="SPECIAL" if c.special else "STANDARD",
                safety_warning=c.safety_warning,
                emergency_notice=c.emergency_notice,
                subtypes=[s.value for s in SpecialSubtype] if c.special else None,
            )
            for c in gateway.categories()
        ]

    @router.post("/reports", response_model=SubmitOut, status_code=status.HTTP_201_CREATED)
    def submit_report(
        request: Request,
        idempotency_key: Annotated[UUID, Header()],
        category_code: Annotated[str, Form(max_length=40)],
        lat: Annotated[float, Form(ge=-90, le=90)],
        lon: Annotated[float, Form(ge=-180, le=180)],
        location_source: Annotated[LocationSource, Form()],
        photo: Annotated[UploadFile, File()],
        location_accuracy_m: Annotated[float | None, Form()] = None,
        description: Annotated[str | None, Form(max_length=2000)] = None,
        special_subtype: Annotated[SpecialSubtype | None, Form()] = None,
        ai_training_consent: Annotated[bool, Form()] = False,
        device_id: Annotated[str | None, Form(max_length=100)] = None,
    ) -> SubmitOut:
        """Reporte sin registro: foto, ubicación y categoría (UX §4, Pantalla 2)."""
        result, record = gateway.submit(
            idempotency_key=idempotency_key,
            category_code=category_code,
            lat=lat,
            lon=lon,
            location_source=location_source,
            location_accuracy_m=location_accuracy_m,
            description=description,
            special_subtype=special_subtype,
            ai_training_consent=ai_training_consent,
            photo=_read_photo(photo),
            device_id=device_id,
            ip=request.client.host if request.client else None,
        )
        return SubmitOut(
            public_code=result.public_code,
            reporter_token=result.reporter_token,
            status=_status(record),
            submitted_at=record.submitted_at,
            territory=TerritoryNamesOut(neighborhood=record.neighborhood, commune=record.commune),
            lookup_url=f"/r/{result.public_code}",
        )

    @router.get("/reports/{code}", response_model=PublicReportOut)
    def public_report(
        code: str, x_reporter_token: Annotated[str | None, Header(max_length=100)] = None
    ) -> PublicReportOut:
        """Consulta pública por código, sin cuenta (UX §4, Pantalla 6). Con el token de quien
        reportó, incluye además el mensaje del moderador (`info_request`)."""
        return _public(gateway.public_report(code, x_reporter_token))

    @router.post("/reports/{code}/photos", status_code=status.HTTP_201_CREATED)
    def add_photo(
        request: Request,
        code: str,
        photo: Annotated[UploadFile, File()],
        x_reporter_token: Annotated[str | None, Header()] = None,
    ) -> dict[str, str]:
        ip = request.client.host if request.client else None
        gateway.add_photo(code, x_reporter_token, _read_photo(photo), ip)
        return {"message": "Gracias. Recibimos tu foto."}

    return router
