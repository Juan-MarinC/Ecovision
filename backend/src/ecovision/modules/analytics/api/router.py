"""Resumen público de la portada (API_DESIGN §2.5) y dashboard del panel (§3, UX §5)."""

from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Annotated, Any, Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

from ecovision.modules.analytics.domain.model import (
    DASHBOARD,
    PUBLIC_SUMMARY,
    Indicator,
    RecentReport,
)


class AnalyticsGateway(Protocol):
    def summary(self, territory_id: UUID | None) -> tuple[dict[str, int], datetime]: ...

    def dashboard(
        self, session: Any, territory_id: UUID | None
    ) -> tuple[dict[str, int], list[RecentReport], datetime]: ...


class IndicatorOut(BaseModel):
    code: str
    label: str
    value: int
    definition: str


class SummaryOut(BaseModel):
    indicators: list[IndicatorOut]
    as_of: datetime


class RecentOut(BaseModel):
    public_code: str
    category_code: str
    status: str
    submitted_at: datetime


class DashboardOut(SummaryOut):
    recent_reports: list[RecentOut]


def _indicators(which: Sequence[Indicator], values: dict[str, int]) -> list[IndicatorOut]:
    return [
        IndicatorOut(code=i.code, label=i.label, value=values[i.code], definition=i.definition)
        for i in which
    ]


def build_router(gateway: AnalyticsGateway, auth: Callable[..., Any]) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["analytics"])
    Session = Annotated[Any, Depends(auth)]

    @router.get("/summary", response_model=SummaryOut)
    def summary(response: Response, territory_id: UUID | None = None) -> SummaryOut:
        """Cifras sencillas para la portada, cada una con su definición."""
        values, as_of = gateway.summary(territory_id)
        response.headers["Cache-Control"] = "public, max-age=60"
        return SummaryOut(indicators=_indicators(PUBLIC_SUMMARY, values), as_of=as_of)

    @router.get("/admin/analytics/dashboard", response_model=DashboardOut)
    def dashboard(
        session: Session, response: Response, territory_id: UUID | None = None
    ) -> DashboardOut:
        values, recent, as_of = gateway.dashboard(session, territory_id)
        response.headers["Cache-Control"] = "private, no-store"
        return DashboardOut(
            indicators=_indicators(DASHBOARD, values),
            as_of=as_of,
            recent_reports=[
                RecentOut(
                    public_code=r.public_code,
                    category_code=r.category_code,
                    status=r.status,
                    submitted_at=r.submitted_at,
                )
                for r in recent
            ],
        )

    return router
