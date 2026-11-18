from datetime import datetime
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from ecovision.modules.geospatial.domain.model import (
    CoverageArea,
    DataSource,
    GeoPoint,
    TerritoryFeature,
    TerritoryLevel,
    TerritoryPath,
)


class VersionOutcome(StrEnum):
    INSERTED = "inserted"
    REPLACED = "replaced"  # versión anterior cerrada (valid_to) y nueva insertada
    UNCHANGED = "unchanged"


class TerritoryRepository(Protocol):
    def locate(self, point: GeoPoint, gap_tolerance_m: float) -> TerritoryPath | None: ...

    def register_source(self, source: DataSource, now: datetime) -> UUID: ...

    def apply_version(
        self, feature: TerritoryFeature, parent_id: UUID | None, source_id: UUID, now: datetime
    ) -> tuple[VersionOutcome, UUID]:
        """Inserta, sustituye o deja igual el territorio. Devuelve el id de la versión vigente."""
        ...

    def set_reporting_enabled(self, level: TerritoryLevel, code: str, enabled: bool) -> int: ...

    def coverage(self) -> list[CoverageArea]: ...


class TerritoryFeed(Protocol):
    """Fuente oficial de polígonos (p. ej., servicio ArcGIS de la Alcaldía)."""

    source: DataSource

    def fetch(self, level: TerritoryLevel) -> list[TerritoryFeature]: ...
