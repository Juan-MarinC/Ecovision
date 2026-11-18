from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel

from ecovision.modules.geospatial.domain.model import CoverageArea, TerritoryPath, TerritoryRef

LocateFn = Callable[[float, float, str | None], TerritoryPath]  # lat, lon, IP del cliente
CoverageFn = Callable[[], list[CoverageArea]]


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


class CoverageOut(BaseModel):
    id: UUID
    level: str
    name: str
    bbox: tuple[float, float, float, float]


def build_router(locate: LocateFn, coverage: CoverageFn) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["territories"])

    @router.get("/territories/locate", response_model=LocateOut)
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

    @router.get("/coverage", response_model=list[CoverageOut])
    def list_coverage() -> list[CoverageOut]:
        """Dónde se reciben reportes ahora (cobertura del piloto, Q-4)."""
        return [
            CoverageOut(id=a.id, level=a.level.value, name=a.name, bbox=a.bbox) for a in coverage()
        ]

    return router
