"""Modelo territorial (DOMAIN_MODEL §2.6). Python puro."""

import math
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Any
from uuid import UUID

from ecovision.shared.kernel import DomainError

# Aproximación ecuatorial; suficiente para celdas de decenas de metros.
EARTH_METERS_PER_DEGREE = 111_320.0


class TerritoryLevel(StrEnum):
    METRO_AREA = "METRO_AREA"
    MUNICIPALITY = "MUNICIPALITY"
    COMMUNE = "COMMUNE"
    NEIGHBORHOOD = "NEIGHBORHOOD"


class InvalidGeoPoint(DomainError):
    code = "INVALID_COORDINATES"


class PointOutsideTerritories(DomainError):
    code = "OUTSIDE_TERRITORY"


@dataclass(frozen=True, slots=True)
class GeoPoint:
    lat: float
    lon: float

    def __post_init__(self) -> None:
        if not (math.isfinite(self.lat) and math.isfinite(self.lon)):
            raise InvalidGeoPoint("Las coordenadas deben ser números finitos")
        if not (-90 <= self.lat <= 90 and -180 <= self.lon <= 180):
            raise InvalidGeoPoint("Latitud o longitud fuera de rango")


@dataclass(frozen=True, slots=True)
class TerritoryRef:
    id: UUID
    level: TerritoryLevel
    official_code: str
    name: str
    reporting_enabled: bool


@dataclass(frozen=True, slots=True)
class TerritoryPath:
    """Barrio/vereda y sus ancestros vigentes para un punto."""

    neighborhood: TerritoryRef
    commune: TerritoryRef
    municipality: TerritoryRef

    @property
    def reporting_enabled(self) -> bool:
        # La cobertura se hereda: activar una comuna cubre todos sus barrios (expansión por config).
        return any(
            t.reporting_enabled for t in (self.neighborhood, self.commune, self.municipality)
        )


@dataclass(frozen=True, slots=True)
class CoverageArea:
    """Territorio que recibe reportes, con su rectángulo envolvente (lon/lat mín. y máx.)."""

    id: UUID
    level: TerritoryLevel
    name: str
    bbox: tuple[float, float, float, float]


@dataclass(frozen=True, slots=True)
class TerritoryFeature:
    """Polígono oficial tal como llega de una fuente, en EPSG:4326 (GeoJSON)."""

    level: TerritoryLevel
    official_code: str
    parent_code: str | None
    name: str
    subtype: str | None
    geometry: dict[str, Any]
    source_feature_id: str | None
    source_updated_at: date | None


@dataclass(frozen=True, slots=True)
class DataSource:
    name: str
    publisher: str
    url: str
    license: str | None
    license_verified: bool
    notes: str | None = None


def snap_to_grid(point: GeoPoint, cell_m: float) -> GeoPoint:
    """Ubicación pública aproximada: centro de la celda de `cell_m` metros que contiene el punto.

    Es determinista: el mismo punto siempre cae en la misma celda (no se puede promediar ruido
    aleatorio para recuperar la ubicación exacta).
    """
    if cell_m <= 0:
        raise ValueError("cell_m debe ser positivo")
    lat_step = cell_m / EARTH_METERS_PER_DEGREE
    lat = (math.floor(point.lat / lat_step) + 0.5) * lat_step
    lon_step = cell_m / (EARTH_METERS_PER_DEGREE * math.cos(math.radians(lat)))
    lon = (math.floor(point.lon / lon_step) + 0.5) * lon_step
    return GeoPoint(lat=lat, lon=lon)
