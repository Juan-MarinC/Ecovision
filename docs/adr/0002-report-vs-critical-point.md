# ADR-0002 — Separar Reporte (`Report`) de Punto crítico (`CriticalPoint`)

**Estado:** Aceptado · **Fecha:** 2026-11-17

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Versión inicial |
| 2026-11-17 | **Aceptado** | Decisión Q-1 del responsable del proyecto. Condición: la experiencia ciudadana no debe exponer la distinción. El ciudadano ve un solo estado por elemento del mapa (DOMAIN_MODEL §3.4). |

## Contexto
El documento maestro (§8) define 7 estados para "un reporte". Sin embargo, los estados 3-6 describen un lugar al que se asocian varios reportes, intervenciones y reincidencias (§5, módulos 2 y 5). Con un único objeto no se pueden modelar con coherencia: (a) varios ciudadanos reportando el mismo lugar, (b) duplicados, (c) reaparición del problema tras una limpieza.

## Decisión
- `Report` (módulo community_reports): ciclo `RECEIVED → UNDER_REVIEW → (NEEDS_INFO) → ACCEPTED | REJECTED | DUPLICATE`.
- `CriticalPoint` (módulo monitoring): se crea solo cuando un moderador acepta un reporte. Ciclo `CONFIRMED → IN_INTERVENTION → CLEANUP_PENDING_VERIFICATION → RESOLVED`, con reapertura y `recurrence_count`.
- Los 7 estados del documento maestro se conservan como **proyección pública** (ver DOMAIN_MODEL §3.4).

## Alternativas consideradas
- **Un único agregado con 7 estados:** más simple al principio, pero obliga a duplicar historiales o a perder la reincidencia y la relación entre varios reportes. Rechazada.
- **Agrupación automática por proximidad:** contradice la exigencia de que una persona verifique, y produce errores en calles densas. Rechazada. El sistema solo sugiere.

## Consecuencias
+ Reincidencia, duplicados e indicadores (puntos activos frente a reportes recibidos) quedan bien definidos.
+ El ciudadano sigue viendo un único estado comprensible.
− Un concepto más que explicar en el panel administrativo (mitigación: la línea de tiempo del punto muestra sus reportes).
