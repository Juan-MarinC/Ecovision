"""Panel de puntos críticos (API_DESIGN §3.4): lista, línea de tiempo y verificación de limpieza.

La sesión llega como dependencia opaca desde el composition root: monitoring no conoce identity."""

from collections.abc import Callable
from datetime import date, datetime
from typing import Annotated, Any, Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Response
from pydantic import BaseModel, Field

from ecovision.modules.monitoring.application.use_cases import PointState
from ecovision.modules.monitoring.application.views import PointAdminDetail, PointSummary
from ecovision.modules.monitoring.domain.model import (
    PUBLIC_STATUS,
    CleanupDecision,
    CriticalPointStatus,
)
from ecovision.shared.kernel.params import expected_version, make_cursor, parse_cursor


class CriticalPointsGateway(Protocol):
    def list_points(
        self,
        session: Any,
        statuses: list[CriticalPointStatus],
        before: tuple[datetime, UUID] | None,
        limit: int,
    ) -> list[PointSummary]: ...

    def point_detail(self, session: Any, point_id: UUID) -> PointAdminDetail: ...

    def verify_cleanup(
        self,
        session: Any,
        point_id: UUID,
        decision: CleanupDecision,
        *,
        evidence: list[UUID],
        intervention_id: UUID | None,
        notes: str | None,
        expected_version: int,
    ) -> PointState: ...


class PublicStatusOut(BaseModel):
    code: str
    label: str
    color: str


class SummaryOut(BaseModel):
    id: UUID
    public_code: str
    status: CriticalPointStatus
    public_status: PublicStatusOut
    recurrence_count: int
    neighborhood: str
    opened_at: datetime
    last_status_change_at: datetime
    cleanup_signals: int


class ListOut(BaseModel):
    items: list[SummaryOut]
    next_cursor: str | None


class HistoryOut(BaseModel):
    from_status: CriticalPointStatus | None
    to_status: CriticalPointStatus
    actor_type: str
    reason_code: str | None
    at: datetime


class VerificationOut(BaseModel):
    id: UUID
    decision: str
    intervention_id: UUID | None
    evidence: list[UUID]
    notes: str | None
    verified_at: datetime


class LinkedReportOut(BaseModel):
    id: UUID
    public_code: str
    submitted_at: datetime


class PhotoOut(BaseModel):
    id: UUID
    phase: str
    url: str
    moderation_status: str


class InterventionOut(BaseModel):
    id: UUID
    status: str
    organization_id: UUID | None
    responsible_name: str | None
    planned_date: date | None
    started_at: datetime | None
    completed_at: datetime | None
    observations: str | None
    version: int
    photos: list[PhotoOut]


class DetailOut(BaseModel):
    id: UUID
    public_code: str
    status: CriticalPointStatus
    public_status: PublicStatusOut
    version: int
    recurrence_count: int
    neighborhood: str
    lat: float
    lon: float
    opened_at: datetime
    resolved_at: datetime | None
    reports: list[LinkedReportOut]
    interventions: list[InterventionOut]
    verifications: list[VerificationOut]
    history: list[HistoryOut]


class VerificationIn(BaseModel):
    decision: CleanupDecision
    evidence_media_ids: list[UUID] = Field(default_factory=list, max_length=20)
    intervention_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=4000)


class StateOut(BaseModel):
    status: CriticalPointStatus
    public_status: PublicStatusOut
    recurrence_count: int
    version: int


def _public(status: CriticalPointStatus) -> PublicStatusOut:
    s = PUBLIC_STATUS[status]
    return PublicStatusOut(code=s.code, label=s.label, color=s.color)


def build_admin_router(gateway: CriticalPointsGateway, auth: Callable[..., Any]) -> APIRouter:
    router = APIRouter(prefix="/api/v1/admin/critical-points", tags=["admin-critical-points"])
    Session = Annotated[Any, Depends(auth)]

    @router.get("", response_model=ListOut)
    def list_points(
        session: Session,
        status: Annotated[list[CriticalPointStatus] | None, Query()] = None,
        cursor: Annotated[str | None, Query(max_length=100)] = None,
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
    ) -> ListOut:
        items = gateway.list_points(
            session, status or list(CriticalPointStatus), parse_cursor(cursor), limit
        )
        last = items[-1] if len(items) == limit else None
        return ListOut(
            items=[
                SummaryOut(
                    id=i.id,
                    public_code=i.public_code,
                    status=i.status,
                    public_status=_public(i.status),
                    recurrence_count=i.recurrence_count,
                    neighborhood=i.neighborhood,
                    opened_at=i.opened_at,
                    last_status_change_at=i.last_status_change_at,
                    cleanup_signals=i.cleanup_signals,
                )
                for i in items
            ],
            next_cursor=make_cursor(last.opened_at, last.id) if last else None,
        )

    @router.get("/{point_id}", response_model=DetailOut)
    def point_detail(session: Session, point_id: UUID, response: Response) -> DetailOut:
        d = gateway.point_detail(session, point_id)
        p = d.point
        response.headers["ETag"] = f'"{p.version}"'
        response.headers["Cache-Control"] = "private, no-store"
        return DetailOut(
            id=p.id,
            public_code=p.public_code,
            status=p.status,
            public_status=_public(p.status),
            version=p.version,
            recurrence_count=p.recurrence_count,
            neighborhood=p.neighborhood,
            lat=p.lat,
            lon=p.lon,
            opened_at=p.opened_at,
            resolved_at=p.resolved_at,
            reports=[
                LinkedReportOut(id=r.id, public_code=r.public_code, submitted_at=r.submitted_at)
                for r in d.reports
            ],
            interventions=[
                InterventionOut(
                    id=i.id,
                    status=i.status,
                    organization_id=i.organization_id,
                    responsible_name=i.responsible_name,
                    planned_date=i.planned_date,
                    started_at=i.started_at,
                    completed_at=i.completed_at,
                    observations=i.observations,
                    version=i.version,
                    photos=[
                        PhotoOut(
                            id=ph.media_id,
                            phase=ph.phase,
                            url=f"/api/v1/admin/interventions/{i.id}/photos/{ph.media_id}",
                            moderation_status=ph.moderation_status,
                        )
                        for ph in i.photos
                    ],
                )
                for i in d.interventions
            ],
            verifications=[
                VerificationOut(
                    id=v.id,
                    decision=v.decision,
                    intervention_id=v.intervention_id,
                    evidence=list(v.evidence),
                    notes=v.notes,
                    verified_at=v.verified_at,
                )
                for v in p.verifications
            ],
            history=[
                HistoryOut(
                    from_status=h.from_status,
                    to_status=h.to_status,
                    actor_type=h.actor_type,
                    reason_code=h.reason_code,
                    at=h.at,
                )
                for h in p.history
            ],
        )

    @router.post("/{point_id}/cleanup-verification", response_model=StateOut)
    def verify_cleanup(
        session: Session,
        point_id: UUID,
        body: VerificationIn,
        response: Response,
        if_match: Annotated[str | None, Header()] = None,
    ) -> StateOut:
        """RN-12: aprobar resuelve el punto; rechazar lo devuelve a "Problema confirmado"."""
        state = gateway.verify_cleanup(
            session,
            point_id,
            body.decision,
            evidence=body.evidence_media_ids,
            intervention_id=body.intervention_id,
            notes=body.notes,
            expected_version=expected_version(if_match),
        )
        response.headers["ETag"] = f'"{state.version}"'
        return StateOut(
            status=state.status,
            public_status=_public(state.status),
            recurrence_count=state.recurrence_count,
            version=state.version,
        )

    return router
