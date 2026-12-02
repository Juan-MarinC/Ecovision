"""Panel de moderación (API_DESIGN §5): cola, detalle con candidatos a duplicado y decisiones.

La sesión llega como dependencia opaca desde el composition root: reports no conoce identity."""

from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any, Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Response
from pydantic import BaseModel, Field

from ecovision.modules.reports.application.ports import AdminReportSummary, ModerationDetail
from ecovision.modules.reports.application.use_cases import DecisionCommand
from ecovision.modules.reports.domain.model import (
    Decision,
    PointMode,
    RejectReason,
    ReportStatus,
)
from ecovision.shared.kernel.params import (
    InvalidCursor,
    expected_version,
    make_cursor,
    parse_cursor,
)

OPEN_STATUSES = [ReportStatus.RECEIVED, ReportStatus.UNDER_REVIEW, ReportStatus.NEEDS_INFO]


class ModerationGateway(Protocol):
    def list_reports(
        self,
        session: Any,
        statuses: list[ReportStatus],
        before: tuple[bool, datetime, UUID] | None,
        limit: int,
    ) -> list[AdminReportSummary]: ...

    def report_detail(self, session: Any, report_id: UUID) -> ModerationDetail: ...

    def photo(self, session: Any, report_id: UUID, media_id: UUID) -> tuple[bytes, str]: ...

    def decide(self, session: Any, cmd: DecisionCommand) -> tuple[ReportStatus, int]: ...

    def actor_id(self, session: Any) -> UUID: ...


class SummaryOut(BaseModel):
    id: UUID
    public_code: str
    category: str
    status: ReportStatus
    submitted_at: datetime
    neighborhood: str
    photo_count: int
    special: bool  # RN-29: residuos peligrosos o especiales, primero


class ListOut(BaseModel):
    items: list[SummaryOut]
    next_cursor: str | None


class PhotoOut(BaseModel):
    id: UUID
    url: str
    moderation_status: str
    # «Sugerencia automática» del ai-engine (modo sombra): orienta, nunca decide.
    analysis: dict[str, Any] | None = None


class HistoryOut(BaseModel):
    from_status: ReportStatus | None
    to_status: ReportStatus
    actor_type: str
    reason_code: str | None
    at: datetime


class NearbyReportOut(BaseModel):
    id: UUID
    public_code: str
    status: ReportStatus
    submitted_at: datetime
    distance_m: float


class NearbyPointOut(BaseModel):
    id: UUID
    public_code: str
    status: str
    distance_m: float
    suggested_mode: PointMode  # RN-11: un punto solucionado se reabre, no se vincula


class DetailOut(BaseModel):
    id: UUID
    public_code: str
    category_code: str
    category: str
    special_subtype: str | None
    description: str | None
    status: ReportStatus
    version: int
    submitted_at: datetime
    neighborhood: str
    lat: float
    lon: float
    location_source: str
    location_accuracy_m: float | None
    critical_point_id: UUID | None
    duplicate_of_code: str | None
    info_request: str | None
    photos: list[PhotoOut]
    history: list[HistoryOut]
    duplicate_candidates: list[NearbyReportOut]
    nearby_points: list[NearbyPointOut]


class DecisionIn(BaseModel):
    decision: Decision
    point_mode: PointMode | None = None
    point_id: UUID | None = None
    duplicate_of: UUID | None = None
    reason: RejectReason | None = None
    message: str | None = Field(default=None, max_length=2000)


class DecisionOut(BaseModel):
    status: ReportStatus
    version: int


def _queue_cursor(raw: str | None) -> tuple[bool, datetime, UUID] | None:
    """Cursor de la cola: "<0|1>.<fecha>_<id>" (el primer dígito sigue el orden de RN-29)."""
    if raw is None:
        return None
    flag, dot, rest = raw.partition(".")
    parsed = parse_cursor(rest) if dot and flag in ("0", "1") else None
    if parsed is None:
        raise InvalidCursor("El cursor de paginación no es válido")
    return flag == "1", parsed[0], parsed[1]


def build_admin_router(gateway: ModerationGateway, auth: Callable[..., Any]) -> APIRouter:
    router = APIRouter(prefix="/api/v1/admin/reports", tags=["admin-reports"])
    Session = Annotated[Any, Depends(auth)]

    @router.get("", response_model=ListOut)
    def list_reports(
        session: Session,
        status: Annotated[list[ReportStatus] | None, Query()] = None,
        cursor: Annotated[str | None, Query(max_length=100)] = None,
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
    ) -> ListOut:
        items = gateway.list_reports(session, status or OPEN_STATUSES, _queue_cursor(cursor), limit)
        last = items[-1] if len(items) == limit else None
        return ListOut(
            items=[
                SummaryOut(
                    id=i.id,
                    public_code=i.public_code,
                    category=i.category_name,
                    status=i.status,
                    submitted_at=i.submitted_at,
                    neighborhood=i.neighborhood,
                    photo_count=i.photo_count,
                    special=i.special,
                )
                for i in items
            ],
            next_cursor=f"{int(last.special)}.{make_cursor(last.submitted_at, last.id)}"
            if last
            else None,
        )

    @router.get("/{report_id}", response_model=DetailOut)
    def report_detail(session: Session, report_id: UUID, response: Response) -> DetailOut:
        d = gateway.report_detail(session, report_id)
        r = d.report
        response.headers["ETag"] = f'"{r.version}"'
        response.headers["Cache-Control"] = "private, no-store"
        return DetailOut(
            id=r.id,
            public_code=r.public_code,
            category_code=r.category_code,
            category=r.category_name,
            special_subtype=r.special_subtype,
            description=r.description,
            status=r.status,
            version=r.version,
            submitted_at=r.submitted_at,
            neighborhood=r.neighborhood,
            lat=r.lat,
            lon=r.lon,
            location_source=r.location_source,
            location_accuracy_m=r.location_accuracy_m,
            critical_point_id=r.critical_point_id,
            duplicate_of_code=r.duplicate_of_code,
            info_request=r.info_request,
            photos=[
                PhotoOut(
                    id=p.media_id,
                    url=f"/api/v1/admin/reports/{r.id}/photos/{p.media_id}",
                    moderation_status=p.moderation_status,
                    analysis=dict(a) if (a := d.photo_analyses.get(p.media_id)) else None,
                )
                for p in r.photos
            ],
            history=[
                HistoryOut(
                    from_status=h.from_status,
                    to_status=h.to_status,
                    actor_type=h.actor_type,
                    reason_code=h.reason_code,
                    at=h.at,
                )
                for h in r.history
            ],
            duplicate_candidates=[
                NearbyReportOut(
                    id=n.id,
                    public_code=n.public_code,
                    status=n.status,
                    submitted_at=n.submitted_at,
                    distance_m=round(n.distance_m, 1),
                )
                for n in d.nearby_reports
            ],
            nearby_points=[
                NearbyPointOut(
                    id=p.id,
                    public_code=p.public_code,
                    status=p.status,
                    distance_m=round(p.distance_m, 1),
                    suggested_mode=PointMode.REOPEN if p.status == "RESOLVED" else PointMode.LINK,
                )
                for p in d.nearby_points
            ],
        )

    @router.get("/{report_id}/photos/{media_id}")
    def photo(session: Session, report_id: UUID, media_id: UUID) -> Response:
        content, mime = gateway.photo(session, report_id, media_id)
        return Response(
            content,
            media_type=mime,
            headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
        )

    def _decide(session: Any, report_id: UUID, version: int, body: DecisionIn) -> DecisionOut:
        status, new_version = gateway.decide(
            session,
            DecisionCommand(
                report_id=report_id,
                expected_version=version,
                decision=body.decision,
                actor_id=gateway.actor_id(session),
                point_mode=body.point_mode,
                point_id=body.point_id,
                duplicate_of=body.duplicate_of,
                reason=body.reason,
                message=body.message,
            ),
        )
        return DecisionOut(status=status, version=new_version)

    @router.post("/{report_id}/review", response_model=DecisionOut)
    def review(
        session: Session,
        report_id: UUID,
        response: Response,
        if_match: Annotated[str | None, Header()] = None,
    ) -> DecisionOut:
        """Toma el reporte para revisión (RECEIVED -> UNDER_REVIEW)."""
        out = _decide(
            session, report_id, expected_version(if_match), DecisionIn(decision=Decision.REVIEW)
        )
        response.headers["ETag"] = f'"{out.version}"'
        return out

    @router.post("/{report_id}/decisions", response_model=DecisionOut)
    def decide(
        session: Session,
        report_id: UUID,
        body: DecisionIn,
        response: Response,
        if_match: Annotated[str | None, Header()] = None,
    ) -> DecisionOut:
        out = _decide(session, report_id, expected_version(if_match), body)
        response.headers["ETag"] = f'"{out.version}"'
        return out

    return router
