from collections import Counter
from dataclasses import dataclass, field
from uuid import UUID

from ecovision.modules.geospatial.application.ports import (
    TerritoryFeed,
    TerritoryRepository,
    VersionOutcome,
)
from ecovision.modules.geospatial.domain.model import (
    GeoPoint,
    PointOutsideTerritories,
    TerritoryLevel,
    TerritoryPath,
)
from ecovision.shared.kernel import Clock, DomainError, NotFoundError

# Cada nivel necesita a su padre ya cargado.
IMPORT_ORDER = (TerritoryLevel.MUNICIPALITY, TerritoryLevel.COMMUNE, TerritoryLevel.NEIGHBORHOOD)


class UnknownParentTerritory(DomainError):
    code = "UNKNOWN_PARENT_TERRITORY"


@dataclass
class LocatePoint:
    repository: TerritoryRepository
    gap_tolerance_m: float

    def execute(self, lat: float, lon: float) -> TerritoryPath:
        path = self.repository.locate(GeoPoint(lat, lon), self.gap_tolerance_m)
        if path is None:
            raise PointOutsideTerritories(
                "La ubicación no está dentro de ningún territorio cargado"
            )
        return path


@dataclass
class ImportReport:
    by_level: dict[TerritoryLevel, Counter[VersionOutcome]] = field(default_factory=dict)


@dataclass
class ImportTerritories:
    """RN-23: solo desde fuentes registradas. Una nueva versión cierra la anterior sin tocar el
    historial: los reportes conservan el territorio asignado en su momento."""

    repository: TerritoryRepository
    feed: TerritoryFeed
    clock: Clock

    def execute(self) -> ImportReport:
        now = self.clock.now()
        source_id = self.repository.register_source(self.feed.source, now)
        report = ImportReport()
        parents: dict[str, UUID] = {}  # códigos del nivel anterior -> id vigente
        for level in IMPORT_ORDER:
            counts: Counter[VersionOutcome] = Counter()
            current: dict[str, UUID] = {}
            for feature in self.feed.fetch(level):
                parent_id = None
                if level is not TerritoryLevel.MUNICIPALITY:
                    if feature.parent_code not in parents:
                        raise UnknownParentTerritory(
                            f"{level} {feature.official_code}: no existe el padre"
                            f" {feature.parent_code!r} en esta importación"
                        )
                    parent_id = parents[feature.parent_code]
                outcome, territory_id = self.repository.apply_version(
                    feature, parent_id, source_id, now
                )
                counts[outcome] += 1
                current[feature.official_code] = territory_id
            report.by_level[level] = counts
            parents = current
        return report


@dataclass
class SetReportingEnabled:
    """Activa o desactiva la recepción de reportes en un territorio (cobertura, Q-4)."""

    repository: TerritoryRepository

    def execute(self, level: TerritoryLevel, code: str, enabled: bool) -> int:
        updated = self.repository.set_reporting_enabled(level, code, enabled)
        if updated == 0:
            raise NotFoundError(f"No existe un {level} vigente con código {code}")
        return updated
