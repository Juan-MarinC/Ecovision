# ADR-0001 — Monolito modular con arquitectura hexagonal

**Estado:** Aceptado · **Fecha:** 2026-11-17

## Contexto
Hay 10 módulos funcionales, un equipo pequeño y un piloto de un solo barrio. El documento maestro exige arquitectura hexagonal, DDD donde aporte valor y evitar microservicios prematuros.

## Decisión
Un único backend desplegable (FastAPI) organizado en módulos con capas `domain / application / infrastructure / api`. Comunicación entre módulos mediante facades y eventos. Reglas de dependencia verificadas con import-linter en CI. Dos procesos con la misma imagen: `api` y `worker`.

## Alternativas consideradas
- **Microservicios por módulo:** despliegue, observabilidad y consistencia distribuida desproporcionados para el piloto. Rechazada.
- **Monolito por capas sin módulos:** rápido al inicio, pero los límites se erosionan y el código se acopla. Rechazada.
- **Hexagonal "estricta" con DTOs y mappers para todo:** demasiado código ceremonial. Se adopta una versión pragmática: el dominio es puro, y los DTOs solo existen en las facades y en la API.

## Consecuencias
+ Transacciones ACID entre módulos, un solo despliegue y depuración sencilla.
+ Cualquier módulo puede extraerse más adelante porque su facade y sus eventos ya son el contrato.
− Requiere disciplina, que se refuerza con import-linter y revisiones.
− Escala como unidad (aceptable para el volumen previsto).

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Versión inicial |
| 2026-11-17 | **Aceptado** | Aceptación formal por el responsable del proyecto (puerta G1), sin objeciones. |
