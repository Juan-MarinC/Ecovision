"""Repositorio territorial sobre PostGIS. Todo el SQL va parametrizado."""

import json
from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, Row, text

from ecovision.modules.geospatial.application.ports import VersionOutcome
from ecovision.modules.geospatial.domain.model import (
    CoverageArea,
    DataSource,
    GeoPoint,
    TerritoryFeature,
    TerritoryLevel,
    TerritoryPath,
    TerritoryRef,
)
from ecovision.shared.kernel import new_id

# GeoJSON (EPSG:4326) -> MultiPolygon válido. ST_MakeValid puede devolver una colección; nos
# quedamos solo con los polígonos.
_GEOM_SQL = (
    "ST_Multi(ST_CollectionExtract(ST_MakeValid("
    "ST_SetSRID(ST_GeomFromGeoJSON(:geometry), 4326)), 3))"
)

_LOCATE_SQL = text("""
    WITH hit AS (
      SELECT id FROM geo.territories
      WHERE level = 'NEIGHBORHOOD' AND valid_to IS NULL
        AND ST_Covers(geom, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326))
      UNION ALL
      -- Punto en un hueco o borde entre polígonos: el barrio más cercano dentro de la tolerancia.
      (SELECT id FROM geo.territories
       WHERE level = 'NEIGHBORHOOD' AND valid_to IS NULL
         AND ST_DWithin(geom::geography,
                        ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography, :tolerance)
       ORDER BY geom::geography <-> ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
       LIMIT 1)
      LIMIT 1
    )
    SELECT n.id, n.official_code, n.name, n.reporting_enabled,
           c.id, c.official_code, c.name, c.reporting_enabled,
           m.id, m.official_code, m.name, m.reporting_enabled
    FROM hit
    JOIN geo.territories n ON n.id = hit.id
    JOIN geo.territories c ON c.id = n.parent_id
    JOIN geo.territories m ON m.id = c.parent_id
""")


class PostgisTerritoryRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def locate(self, point: GeoPoint, gap_tolerance_m: float) -> TerritoryPath | None:
        row = self._conn.execute(
            _LOCATE_SQL, {"lat": point.lat, "lon": point.lon, "tolerance": gap_tolerance_m}
        ).one_or_none()
        if row is None:
            return None
        levels = (TerritoryLevel.NEIGHBORHOOD, TerritoryLevel.COMMUNE, TerritoryLevel.MUNICIPALITY)
        refs = [
            TerritoryRef(row[i], level, row[i + 1], row[i + 2], row[i + 3])
            for i, level in zip((0, 4, 8), levels, strict=True)
        ]
        return TerritoryPath(neighborhood=refs[0], commune=refs[1], municipality=refs[2])

    def register_source(self, source: DataSource, now: datetime) -> UUID:
        row = self._conn.execute(
            text("""
                INSERT INTO geo.data_sources
                  (id, name, publisher, url, license, license_verified, retrieved_at, notes)
                VALUES (:id, :name, :publisher, :url, :license, :verified, :now, :notes)
                ON CONFLICT (name) DO UPDATE SET
                  url = EXCLUDED.url, license = EXCLUDED.license,
                  license_verified = EXCLUDED.license_verified,
                  retrieved_at = EXCLUDED.retrieved_at, notes = EXCLUDED.notes
                RETURNING id
            """),
            {
                "id": new_id(),
                "name": source.name,
                "publisher": source.publisher,
                "url": source.url,
                "license": source.license,
                "verified": source.license_verified,
                "now": now,
                "notes": source.notes,
            },
        ).one()
        return UUID(str(row[0]))

    def apply_version(
        self, feature: TerritoryFeature, parent_id: UUID | None, source_id: UUID, now: datetime
    ) -> tuple[VersionOutcome, UUID]:
        params = {
            "level": feature.level.value,
            "parent_id": parent_id,
            "code": feature.official_code,
            "geometry": json.dumps(feature.geometry),
            "name": feature.name,
            "source_id": source_id,
        }
        # La versión vigente se identifica por nivel + código dentro de la fuente, no por el id
        # del padre: si el padre cambió de versión, el hijo también pasa a una versión nueva.
        current = self._conn.execute(
            text(f"""
                SELECT id, (name = :name
                            AND parent_id IS NOT DISTINCT FROM :parent_id
                            AND ST_Equals(geom, {_GEOM_SQL})) AS same
                FROM geo.territories
                WHERE level = :level AND official_code = :code AND source_id = :source_id
                  AND valid_to IS NULL
                FOR UPDATE
            """),  # noqa: S608 - _GEOM_SQL es una constante; los valores van parametrizados
            params,
        ).one_or_none()

        if current is not None and current.same:
            return VersionOutcome.UNCHANGED, UUID(str(current.id))
        if current is not None:
            # Cierra la versión vigente; la cobertura configurada se hereda en la nueva.
            self._conn.execute(
                text("UPDATE geo.territories SET valid_to = :now WHERE id = :id"),
                {"now": now, "id": current.id},
            )

        new = new_id()
        self._conn.execute(
            text(f"""
                INSERT INTO geo.territories
                  (id, level, subtype, parent_id, official_code, name, geom, source_id,
                   source_feature_id, source_updated_at, valid_from, reporting_enabled)
                VALUES (:id, :level, :subtype, :parent_id, :code, :name, {_GEOM_SQL}, :source_id,
                        :feature_id, :source_updated_at, :now,
                        COALESCE((SELECT reporting_enabled FROM geo.territories
                                  WHERE id = :previous), false))
            """),  # noqa: S608 - _GEOM_SQL es una constante; los valores van parametrizados
            {
                **params,
                "id": new,
                "subtype": feature.subtype,
                "feature_id": feature.source_feature_id,
                "source_updated_at": feature.source_updated_at,
                "now": now,
                "previous": current.id if current is not None else None,
            },
        )
        outcome = VersionOutcome.REPLACED if current is not None else VersionOutcome.INSERTED
        return outcome, new

    def set_reporting_enabled(self, level: TerritoryLevel, code: str, enabled: bool) -> int:
        result = self._conn.execute(
            text("""
                UPDATE geo.territories SET reporting_enabled = :enabled
                WHERE level = :level AND official_code = :code AND valid_to IS NULL
            """),
            {"enabled": enabled, "level": level.value, "code": code},
        )
        return result.rowcount

    def scope_options(self) -> list[Row[tuple[UUID, str, str, UUID | None]]]:
        """Comunas y barrios vigentes (id, level, name, parent_id), para elegir el alcance de un
        rol del personal."""
        return list(
            self._conn.execute(
                text("""SELECT id, level, name, parent_id FROM geo.territories
                        WHERE valid_to IS NULL AND level IN ('COMMUNE', 'NEIGHBORHOOD')
                        ORDER BY level, name""")
            ).all()
        )

    def coverage(self) -> list[CoverageArea]:
        rows = self._conn.execute(
            text("""
            SELECT id, level, name, ST_XMin(geom), ST_YMin(geom), ST_XMax(geom), ST_YMax(geom)
            FROM geo.territories WHERE valid_to IS NULL AND reporting_enabled
            ORDER BY level, name""")
        ).all()
        return [
            CoverageArea(r[0], TerritoryLevel(r[1]), r[2], (r[3], r[4], r[5], r[6])) for r in rows
        ]

    def ancestor_ids(self, territory_id: UUID) -> list[UUID]:
        """El territorio y todos sus ancestros (para `Principal.can`)."""
        return list(
            self._conn.execute(
                text("""WITH RECURSIVE up(id, parent_id, depth) AS (
                          SELECT id, parent_id, 0 FROM geo.territories WHERE id = :id
                          UNION ALL
                          SELECT t.id, t.parent_id, up.depth + 1
                          FROM geo.territories t JOIN up ON t.id = up.parent_id
                          WHERE up.depth < 10
                        )
                        SELECT id FROM up"""),
                {"id": territory_id},
            ).scalars()
        )

    def descendant_ids(self, root_ids: list[UUID]) -> list[UUID]:
        """Los territorios dados y todos sus descendientes (alcance de un moderador)."""
        return list(
            self._conn.execute(
                text("""WITH RECURSIVE down(id, depth) AS (
                          SELECT id, 0 FROM geo.territories WHERE id = ANY(:roots)
                          UNION ALL
                          SELECT t.id, down.depth + 1
                          FROM geo.territories t JOIN down ON t.parent_id = down.id
                          WHERE down.depth < 10
                        )
                        SELECT DISTINCT id FROM down"""),
                {"roots": root_ids},
            ).scalars()
        )
