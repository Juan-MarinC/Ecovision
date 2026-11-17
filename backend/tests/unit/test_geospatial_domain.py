import math
from uuid import uuid4

import pytest

from ecovision.modules.geospatial.domain.model import (
    EARTH_METERS_PER_DEGREE,
    GeoPoint,
    InvalidGeoPoint,
    TerritoryLevel,
    TerritoryPath,
    TerritoryRef,
    snap_to_grid,
)


@pytest.mark.parametrize(
    ("lat", "lon"), [(91, 0), (-91, 0), (0, 181), (0, -181), (math.nan, 0), (0, math.inf)]
)
def test_geopoint_rejects_invalid_coordinates(lat: float, lon: float) -> None:
    with pytest.raises(InvalidGeoPoint):
        GeoPoint(lat, lon)


def _approx_distance_m(a: GeoPoint, b: GeoPoint) -> float:
    dy = (a.lat - b.lat) * EARTH_METERS_PER_DEGREE
    dx = (a.lon - b.lon) * EARTH_METERS_PER_DEGREE * math.cos(math.radians(a.lat))
    return math.hypot(dx, dy)


def test_snap_to_grid_is_deterministic_and_stays_within_the_cell() -> None:
    point = GeoPoint(6.3091, -75.5682)  # coordenada de ejemplo cerca de Tejelo
    snapped = snap_to_grid(point, 50)
    assert snap_to_grid(point, 50) == snapped
    assert snapped != point
    # El centro de la celda está como mucho a media diagonal (50 * √2 / 2 ≈ 35,4 m).
    assert _approx_distance_m(point, snapped) <= 50 * math.sqrt(2) / 2 + 0.5


def test_nearby_points_in_the_same_cell_share_the_public_location() -> None:
    base = snap_to_grid(GeoPoint(6.3091, -75.5682), 100)
    neighbours = [GeoPoint(base.lat + d, base.lon - d) for d in (0.0001, -0.0001, 0.00005)]
    assert {snap_to_grid(p, 100) for p in neighbours} == {base}


def test_snap_to_grid_requires_positive_cell() -> None:
    with pytest.raises(ValueError, match="positivo"):
        snap_to_grid(GeoPoint(0, 0), 0)


def _ref(level: TerritoryLevel, enabled: bool) -> TerritoryRef:
    return TerritoryRef(uuid4(), level, "x", "x", enabled)


@pytest.mark.parametrize(
    ("neighborhood", "commune", "municipality", "expected"),
    [
        (False, False, False, False),
        (True, False, False, True),
        (False, True, False, True),  # activar la comuna cubre todos sus barrios
        (False, False, True, True),
    ],
)
def test_reporting_coverage_is_inherited_from_any_ancestor(
    neighborhood: bool, commune: bool, municipality: bool, expected: bool
) -> None:
    path = TerritoryPath(
        _ref(TerritoryLevel.NEIGHBORHOOD, neighborhood),
        _ref(TerritoryLevel.COMMUNE, commune),
        _ref(TerritoryLevel.MUNICIPALITY, municipality),
    )
    assert path.reporting_enabled is expected
