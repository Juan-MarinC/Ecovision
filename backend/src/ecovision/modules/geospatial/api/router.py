from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel

from ecovision.modules.geospatial.domain.model import TerritoryPath, TerritoryRef

LocateFn = Callable[[float, float, str | None], TerritoryPath]  # lat, lon, IP del cliente


class TerritoryOut(BaseModel):
    id: UUID
    code: str
    name: str

    @classmethod
    def of(cls, ref: TerritoryRef) -> TerritoryOut:
        return cls(id=ref.id, code=ref.official_code, name=ref.name)


class LocateOut(BaseModel):
    neighborhood: TerritoryOut
    commune: TerritoryOut
    municipality: TerritoryOut
    reporting_enabled: bool


def build_router(locate: LocateFn) -> APIRouter:
    router = APIRouter(prefix="/api/v1/territories", tags=["territories"])

    @router.get("/locate", response_model=LocateOut)
    def locate_point(
        request: Request,
        lat: Annotated[float, Query(ge=-90, le=90)],
        lon: Annotated[float, Query(ge=-180, le=180)],
    ) -> LocateOut:
        """Barrio, comuna y municipio de una ubicación, y si allí se reciben reportes."""
        path = locate(lat, lon, request.client.host if request.client else None)
        return LocateOut(
            neighborhood=TerritoryOut.of(path.neighborhood),
            commune=TerritoryOut.of(path.commune),
            municipality=TerritoryOut.of(path.municipality),
            reporting_enabled=path.reporting_enabled,
        )

    return router
