# ADR-0004 — Outbox transaccional en PostgreSQL en lugar de un broker de mensajes

**Estado:** Aceptado · **Fecha:** 2026-11-17

## Contexto
Hay efectos asíncronos (análisis de IA, notificaciones, miniaturas) que deben ejecutarse si y solo si la transacción de negocio se confirma. El volumen del piloto es bajo.

## Decisión
Tabla `shared.outbox` escrita en la misma transacción que el cambio de negocio. Un proceso `worker` la consume con `SELECT … FOR UPDATE SKIP LOCKED`, con reintentos y backoff. Los handlers son idempotentes (por `event_id`). Los eventos que deben ser consistentes entre módulos se despachan in-process dentro de la misma UoW.

## Alternativas consideradas
- **Celery + Redis/RabbitMQ:** dos servicios más que operar y sin garantía transaccional nativa (haría falta un outbox de todos modos). Rechazada por ahora.
- **BackgroundTasks de FastAPI:** se pierden si el proceso se reinicia y no tienen reintentos. Rechazada.

## Consecuencias
+ Garantía de entrega al menos una vez sin infraestructura adicional.
+ Escala horizontalmente (varios workers).
− Polling sobre PostgreSQL. Si el volumen crece, se migra a un broker manteniendo el puerto `OutboxPublisher`.

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Versión inicial |
| 2026-11-17 | **Aceptado** | Aceptación formal por el responsable del proyecto (puerta G1), sin objeciones. |
