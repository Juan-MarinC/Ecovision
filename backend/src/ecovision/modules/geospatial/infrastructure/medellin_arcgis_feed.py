"""Fuente oficial: servicio ArcGIS de límites político-administrativos de la Alcaldía de Medellín.

Verificado el 2026-11-17 (EXTERNAL_SOURCES §1.1): capas 0 (barrios y veredas), 1 (comunas y
corregimientos) y 2 (municipio). Se piden en EPSG:4326 (`outSR`) porque la imagen de PostGIS no
incluye EPSG:9377 (ADR-0005). La licencia no está declarada (T-1.9): solo uso local por ahora.
"""

import json
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from typing import Any

from ecovision.modules.geospatial.domain.model import DataSource, TerritoryFeature, TerritoryLevel

BASE_URL = (
    "https://www.medellin.gov.co/servidormapas/rest/services/mapas_nacionales/"
    "VC_Limite_Politico_Admtivo/MapServer"
)
# Identificación honesta del cliente. El servidor rechaza el User-Agent por defecto de algunas
# herramientas; nunca se suplanta un navegador.
USER_AGENT = "EcoVision-territory-import/0.1 (+open-source civic project)"
PAGE_SIZE = 1000  # por debajo del maxRecordCount (2000) del servicio
MUNICIPALITY_CODE = "001"  # código del municipio en esta fuente; todas sus capas son de Medellín

_LAYERS: dict[TerritoryLevel, tuple[int, str, str | None, str]] = {
    # nivel: (capa, campos, campo del código del padre, campo del subtipo)
    TerritoryLevel.MUNICIPALITY: (2, "objectid,codigo,nombre,fecha_actualizacion", None, ""),
    TerritoryLevel.COMMUNE: (
        1,
        "objectid,codigo,nombre,fecha_actualizacion,subtipo_comunacorregimiento",
        None,
        "subtipo_comunacorregimiento",
    ),
    TerritoryLevel.NEIGHBORHOOD: (
        0,
        "objectid,codigo,nombre,fecha_actualizacion,limitecomunacorregimientoid,"
        "subtipo_barriovereda",
        "limitecomunacorregimientoid",
        "subtipo_barriovereda",
    ),
}
_SUBTYPES = {
    TerritoryLevel.COMMUNE: {1: "comuna", 2: "corregimiento"},
    TerritoryLevel.NEIGHBORHOOD: {1: "barrio", 2: "vereda"},
}


class MedellinArcgisFeed:
    source = DataSource(
        name="Alcaldía de Medellín - VC_Limite_Politico_Admtivo",
        publisher="Alcaldía de Medellín (GeoMedellín)",
        url=BASE_URL,
        license=None,
        license_verified=False,
        notes="Licencia no declarada en el servicio (T-1.9). Geometrías solicitadas en EPSG:4326.",
    )

    def __init__(self, timeout_s: float = 60) -> None:
        self._timeout = timeout_s

    def fetch(self, level: TerritoryLevel) -> list[TerritoryFeature]:
        layer, fields, parent_field, subtype_field = _LAYERS[level]
        features: list[TerritoryFeature] = []
        offset = 0
        while True:
            page = self._query(layer, fields, offset)
            for raw in page.get("features", []):
                features.append(self._to_feature(level, raw, parent_field, subtype_field))
            if not page.get("exceededTransferLimit") and not page.get("properties", {}).get(
                "exceededTransferLimit"
            ):
                break
            offset += PAGE_SIZE
        return features

    def _query(self, layer: int, fields: str, offset: int) -> dict[str, Any]:
        params = urllib.parse.urlencode(
            {
                "where": "1=1",
                "outFields": fields,
                "outSR": "4326",
                "f": "geojson",
                "orderByFields": "objectid",
                "resultOffset": offset,
                "resultRecordCount": PAGE_SIZE,
            }
        )
        request = urllib.request.Request(  # noqa: S310 - URL fija https de la fuente oficial
            f"{BASE_URL}/{layer}/query?{params}", headers={"User-Agent": USER_AGENT}
        )
        with urllib.request.urlopen(request, timeout=self._timeout) as response:  # noqa: S310
            data: dict[str, Any] = json.load(response)
        if "error" in data:
            raise RuntimeError(f"Error del servicio ArcGIS (capa {layer}): {data['error']}")
        return data

    @staticmethod
    def _to_feature(
        level: TerritoryLevel, raw: dict[str, Any], parent_field: str | None, subtype_field: str
    ) -> TerritoryFeature:
        props = raw["properties"]
        code = str(props["codigo"])
        updated_ms = props.get("fecha_actualizacion")
        parent_code = (
            MUNICIPALITY_CODE
            if level is TerritoryLevel.COMMUNE
            else props.get(parent_field)
            if parent_field
            else None
        )
        subtype = _SUBTYPES.get(level, {}).get(props.get(subtype_field)) if subtype_field else None
        return TerritoryFeature(
            level=level,
            official_code=code,
            parent_code=parent_code,
            # Algunas áreas oficiales no tienen nombre (p. ej., SN01): se conserva el código.
            name=props.get("nombre") or f"Área sin nombre oficial ({code})",
            subtype=subtype,
            geometry=raw["geometry"],
            source_feature_id=str(props["objectid"]),
            source_updated_at=(
                datetime.fromtimestamp(updated_ms / 1000, tz=UTC).date() if updated_ms else None
            ),
        )
