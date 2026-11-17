# ADR-0005 — Estrategia PostGIS: SRID 4326, distancias con geography e ingestión desde EPSG:9377

**Estado:** Aceptado · **Fecha:** 2026-11-17

## Contexto
Hay que asignar puntos a territorios (intersección), buscar duplicados por distancia en metros y consultar por bbox para el mapa. Los límites oficiales de la Alcaldía están en EPSG:9377 (MAGNA-SIRGAS 2018 / Origen-Nacional, verificado). El frontend (MapLibre) y el GPS usan WGS84.

## Decisión
- Almacenar puntos y polígonos como `geometry(…, 4326)`.
- Distancias con `ST_DWithin(col::geography, …, metros)`, respaldadas por un índice GIST funcional sobre `(col::geography)`.
- Reproyectar EPSG:9377 → 4326 en la herramienta de importación (GDAL), no en runtime.
- Territorios versionados (`valid_from`/`valid_to`).

## Alternativas consideradas
- **Todo en `geography`:** distancias correctas, pero las operaciones con polígonos son más lentas y algunas funciones no están disponibles. Rechazada.
- **Todo en EPSG:9377 (metros):** distancias rápidas en Colombia, pero obliga a transformar en cada respuesta al mapa y no sirve fuera de Colombia. Rechazada.

## Consecuencias
+ Intersecciones rápidas y distancias exactas en metros. Compatible con GeoJSON y MapLibre sin transformar.
− Dos índices espaciales por tabla de puntos (coste de almacenamiento aceptable).
− Hay que verificar que la versión de PostGIS/PROJ incluye EPSG:9377 (tarea T-2.3).

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Versión inicial |
| 2026-11-17 | **Aceptado** | Aceptación formal por el responsable del proyecto (puerta G1), sin objeciones. |
| 2026-11-17 | Aceptado (riesgo confirmado) | La imagen `postgis/postgis:18-3.7` **no incluye EPSG:9377** en `spatial_ref_sys` (verificado). Cambio de implementación: la importación pedirá al servicio ArcGIS de la Alcaldía las geometrías ya reproyectadas (`outSR=4326`), con lo que se evita GDAL. Si falla, se reproyecta con ogr2ogr antes de cargar. La base de datos sigue trabajando solo en 4326. |
| 2026-11-17 | Aceptado (verificado) | La importación real con `outSR=4326` funcionó (T-2.9): 356 polígonos cargados y GDAL no fue necesario. Las geometrías se normalizan con `ST_MakeValid` + `ST_CollectionExtract` + `ST_Multi` antes de guardarse. |
