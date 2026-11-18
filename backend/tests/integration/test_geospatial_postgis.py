"""Integración real con PostGIS usando polígonos SINTÉTICOS en el Atlántico sur (lejos de
Medellín), para no depender de la red ni chocar con los datos oficiales importados."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from ecovision.bootstrap.api import create_app
from ecovision.modules.geospatial.application.ports import VersionOutcome
from ecovision.modules.geospatial.application.use_cases import ImportTerritories
from ecovision.modules.geospatial.domain.model import (
    DataSource,
    GeoPoint,
    TerritoryFeature,
    TerritoryLevel,
)
from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.shared.infrastructure.config import Settings, get_settings

pytestmark = pytest.mark.integration
L = TerritoryLevel


def box(lon0: float, lat0: float, lon1: float, lat1: float) -> dict[str, object]:
    ring = [[lon0, lat0], [lon1, lat0], [lon1, lat1], [lon0, lat1], [lon0, lat0]]
    return {"type": "Polygon", "coordinates": [ring]}


def synthetic_features(commune_lat1: float = -59.9) -> list[TerritoryFeature]:
    def f(
        level: TerritoryLevel, code: str, parent: str | None, geom: dict[str, object]
    ) -> TerritoryFeature:
        return TerritoryFeature(level, code, parent, f"Sintético {code}", None, geom, None, None)

    return [
        f(L.MUNICIPALITY, "M1", None, box(-30.0, -60.0, -29.9, -59.9)),
        f(L.COMMUNE, "C1", "M1", box(-30.0, -60.0, -29.9, commune_lat1)),
        # Entre A y B queda un hueco de 0,0001° de longitud (~5,6 m a 60°S).
        f(L.NEIGHBORHOOD, "A", "C1", box(-30.0, -60.0, -29.95, -59.9)),
        f(L.NEIGHBORHOOD, "B", "C1", box(-29.9499, -60.0, -29.9, -59.9)),
    ]


class Feed:
    def __init__(self, name: str, features: list[TerritoryFeature]) -> None:
        self.source = DataSource(name, "tests", "https://example.invalid", None, False)
        self._features = features

    def fetch(self, level: TerritoryLevel) -> list[TerritoryFeature]:
        return [f for f in self._features if f.level is level]


class Clock:
    def __init__(self) -> None:
        self.t = datetime(2026, 11, 17, tzinfo=UTC)

    def now(self) -> datetime:
        self.t += timedelta(seconds=1)
        return self.t


@pytest.fixture
def source_name(app_engine: Engine) -> Iterator[str]:
    name = f"test-synthetic-{uuid4()}"
    yield name
    with app_engine.begin() as conn:  # limpieza: solo lo que creó este test
        conn.execute(
            text(
                "DELETE FROM geo.territories WHERE source_id IN"
                " (SELECT id FROM geo.data_sources WHERE name = :n)"
            ),
            {"n": name},
        )
        conn.execute(text("DELETE FROM geo.data_sources WHERE name = :n"), {"n": name})


def run_import(engine: Engine, feed: Feed, clock: Clock) -> dict[TerritoryLevel, dict[str, int]]:
    with engine.begin() as conn:
        report = ImportTerritories(PostgisTerritoryRepository(conn), feed, clock).execute()
    return {lvl: {k.value: v for k, v in c.items()} for lvl, c in report.by_level.items()}


def test_import_and_locate(app_engine: Engine, source_name: str) -> None:
    report = run_import(app_engine, Feed(source_name, synthetic_features()), Clock())
    assert report == {
        L.MUNICIPALITY: {"inserted": 1},
        L.COMMUNE: {"inserted": 1},
        L.NEIGHBORHOOD: {"inserted": 2},
    }

    with app_engine.connect() as conn:
        repo = PostgisTerritoryRepository(conn)
        inside_a = repo.locate(GeoPoint(-59.95, -29.97), 25)
        assert inside_a is not None
        assert (
            inside_a.neighborhood.official_code,
            inside_a.commune.official_code,
            inside_a.municipality.official_code,
        ) == ("A", "C1", "M1")
        assert inside_a.reporting_enabled is False

        in_gap = repo.locate(GeoPoint(-59.95, -29.94995), 25)  # en el hueco, a ~2,8 m de A y B
        assert in_gap is not None
        assert in_gap.neighborhood.official_code in {"A", "B"}

        assert repo.locate(GeoPoint(-59.95, -29.94995), 1) is None  # tolerancia menor que el hueco
        assert repo.locate(GeoPoint(-45.0, -20.0), 25) is None  # lejos de todo


def test_reimport_is_idempotent_and_changes_create_new_versions(
    app_engine: Engine, source_name: str
) -> None:
    clock = Clock()
    run_import(app_engine, Feed(source_name, synthetic_features()), clock)
    assert run_import(app_engine, Feed(source_name, synthetic_features()), clock) == {
        L.MUNICIPALITY: {"unchanged": 1},
        L.COMMUNE: {"unchanged": 1},
        L.NEIGHBORHOOD: {"unchanged": 2},
    }

    with app_engine.begin() as conn:
        assert PostgisTerritoryRepository(conn).set_reporting_enabled(L.NEIGHBORHOOD, "A", True)

    # La comuna cambia de geometría: nueva versión, y sus barrios pasan a colgar de ella.
    changed = run_import(
        app_engine, Feed(source_name, synthetic_features(commune_lat1=-59.91)), clock
    )
    assert changed[L.COMMUNE] == {VersionOutcome.REPLACED.value: 1}
    assert changed[L.NEIGHBORHOOD] == {VersionOutcome.REPLACED.value: 2}

    with app_engine.connect() as conn:
        rows = conn.execute(
            text("""
            SELECT t.official_code, count(*) FILTER (WHERE valid_to IS NULL) AS current,
                   count(*) AS versions,
                   bool_or(reporting_enabled) FILTER (WHERE valid_to IS NULL) AS enabled
            FROM geo.territories t JOIN geo.data_sources s ON s.id = t.source_id
            WHERE s.name = :n GROUP BY t.official_code
        """),
            {"n": source_name},
        ).all()
    by_code = {r.official_code: r for r in rows}
    assert all(r.current == 1 for r in rows)  # nunca dos versiones vigentes
    assert by_code["C1"].versions == 2 and by_code["M1"].versions == 1
    assert by_code["A"].enabled is True  # la cobertura configurada se conserva


def test_locate_endpoint(app_engine: Engine, source_name: str) -> None:
    run_import(app_engine, Feed(source_name, synthetic_features()), Clock())
    settings = Settings(database_url=SecretStr(get_settings().database_url.get_secret_value()))
    client = TestClient(create_app(app_engine, settings))

    ok = client.get("/api/v1/territories/locate", params={"lat": -59.95, "lon": -29.92})
    assert ok.status_code == 200
    assert ok.json()["neighborhood"]["code"] == "B"
    assert ok.json()["reporting_enabled"] is False

    outside = client.get("/api/v1/territories/locate", params={"lat": -20, "lon": -45})
    assert outside.status_code == 404
    assert outside.headers["content-type"].startswith("application/problem+json")
    assert outside.json()["code"] == "OUTSIDE_TERRITORY"


def test_official_tejelo_polygon_resolves_to_tejelo_castilla(app_engine: Engine) -> None:
    """Criterio de F2 con los datos oficiales de la Alcaldía. Se omite si no se importaron
    (p. ej., en CI): `python -m ecovision.bootstrap.cli import-medellin-territories`."""
    with app_engine.connect() as conn:
        row = conn.execute(
            text("""
            SELECT ST_Y(p) AS lat, ST_X(p) AS lon FROM (
              SELECT ST_PointOnSurface(t.geom) AS p FROM geo.territories t
              JOIN geo.data_sources s ON s.id = t.source_id
              WHERE t.level = 'NEIGHBORHOOD' AND t.official_code = '0504'
                AND t.valid_to IS NULL AND s.name LIKE 'Alcaldía de Medellín%') x
        """)
        ).one_or_none()
        if row is None:
            pytest.skip("Límites oficiales de Medellín no importados")
        path = PostgisTerritoryRepository(conn).locate(GeoPoint(row.lat, row.lon), 25)
    assert path is not None
    assert (path.neighborhood.name, path.commune.official_code) == ("Tejelo", "05")
