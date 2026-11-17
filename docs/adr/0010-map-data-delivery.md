# ADR-0010 — Entrega de datos al mapa: GeoJSON por bbox con clustering en el cliente; MVT como evolución

**Estado:** Aceptado · **Fecha:** 2026-11-17

## Contexto
El piloto tendrá del orden de cientos o miles de puntos. La expansión al Valle de Aburrá puede elevarlo a decenas de miles.

## Decisión
- `GET /map/features?bbox=…` devuelve GeoJSON (límite de features y bandera `truncated`). MapLibre agrupa en el cliente (clustering de la fuente GeoJSON) y dibuja el heatmap.
- Cuando se superen ~10k puntos visibles o la latencia p95 del mapa supere un umbral **[H]**, se migra a teselas vectoriales generadas con `ST_AsMVT` y cacheadas.

## Alternativas consideradas
- **MVT desde el inicio:** más complejo (endpoint de teselas, caché e invalidación) sin necesidad actual. Pospuesta.
- **Enviar todos los puntos sin bbox:** no escala. Rechazada.

## Consecuencias
+ Implementación simple. La misma consulta sirve para la vista de lista.
− Habrá que migrar si el volumen crece. El contrato de la lista no cambia.

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Versión inicial |
| 2026-11-17 | **Aceptado** | Aceptación formal por el responsable del proyecto (puerta G1), sin objeciones. |
