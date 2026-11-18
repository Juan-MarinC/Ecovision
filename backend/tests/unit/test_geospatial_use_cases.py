from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from ecovision.modules.geospatial.application.ports import VersionOutcome
from ecovision.modules.geospatial.application.use_cases import (
    ImportTerritories,
    LocatePoint,
    SetReportingEnabled,
    UnknownParentTerritory,
)
from ecovision.modules.geospatial.domain.model import (
    CoverageArea,
    DataSource,
    GeoPoint,
    PointOutsideTerritories,
    TerritoryFeature,
    TerritoryLevel,
    TerritoryPath,
)
from ecovision.shared.kernel import NotFoundError

NOW = datetime(2026, 11, 17, tzinfo=UTC)
SOURCE = DataSource("fake", "test", "https://example.invalid", None, False)


class FixedClock:
    def now(self) -> datetime:
        return NOW


def feature(level: TerritoryLevel, code: str, parent: str | None) -> TerritoryFeature:
    return TerritoryFeature(level, code, parent, f"name {code}", None, {}, None, None)


class FakeFeed:
    source = SOURCE

    def __init__(self, features: list[TerritoryFeature]) -> None:
        self._features = features

    def fetch(self, level: TerritoryLevel) -> list[TerritoryFeature]:
        return [f for f in self._features if f.level is level]


class FakeRepository:
    def __init__(self) -> None:
        self.applied: list[tuple[str, UUID | None]] = []
        self.ids: dict[str, UUID] = {}
        self.enabled_rows = 0

    def locate(self, point: GeoPoint, gap_tolerance_m: float) -> TerritoryPath | None:
        return None

    def register_source(self, source: DataSource, now: datetime) -> UUID:
        return uuid4()

    def apply_version(
        self, f: TerritoryFeature, parent_id: UUID | None, source_id: UUID, now: datetime
    ) -> tuple[VersionOutcome, UUID]:
        self.applied.append((f.official_code, parent_id))
        self.ids[f.official_code] = uuid4()
        return VersionOutcome.INSERTED, self.ids[f.official_code]

    def set_reporting_enabled(self, level: TerritoryLevel, code: str, enabled: bool) -> int:
        return self.enabled_rows

    def coverage(self) -> list[CoverageArea]:
        return []


def test_import_links_each_level_to_its_parent_in_order() -> None:
    repo = FakeRepository()
    feed = FakeFeed(
        [
            feature(TerritoryLevel.NEIGHBORHOOD, "0504", "05"),  # llega desordenado a propósito
            feature(TerritoryLevel.COMMUNE, "05", "001"),
            feature(TerritoryLevel.MUNICIPALITY, "001", None),
        ]
    )
    report = ImportTerritories(repo, feed, FixedClock()).execute()

    assert [code for code, _ in repo.applied] == ["001", "05", "0504"]
    assert dict(repo.applied) == {"001": None, "05": repo.ids["001"], "0504": repo.ids["05"]}
    assert report.by_level[TerritoryLevel.NEIGHBORHOOD][VersionOutcome.INSERTED] == 1


def test_import_fails_when_parent_is_missing() -> None:
    feed = FakeFeed(
        [
            feature(TerritoryLevel.MUNICIPALITY, "001", None),
            feature(TerritoryLevel.COMMUNE, "05", "999"),
        ]
    )
    with pytest.raises(UnknownParentTerritory, match="999"):
        ImportTerritories(FakeRepository(), feed, FixedClock()).execute()


def test_locate_outside_any_territory_raises() -> None:
    with pytest.raises(PointOutsideTerritories):
        LocatePoint(FakeRepository(), 25).execute(6.3, -75.5)


def test_enabling_unknown_territory_raises_not_found() -> None:
    with pytest.raises(NotFoundError):
        SetReportingEnabled(FakeRepository()).execute(TerritoryLevel.NEIGHBORHOOD, "x", True)
