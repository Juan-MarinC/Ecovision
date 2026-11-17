# ADR-0003 — Motor de IA como servicio separado y sin estado

**Estado:** Aceptado · **Fecha:** 2026-11-17

## Contexto
El documento maestro exige separar el motor de IA del backend. PyTorch y OpenCV son dependencias pesadas, pueden necesitar GPU y evolucionan a otro ritmo. La IA nunca decide estados.

## Decisión
- `ai-engine`: servicio HTTP interno (`POST /v1/analyses`) **sin base de datos**. Recibe una URL prefirmada de la imagen y devuelve calidad, detecciones y versión del modelo.
- El backend (módulo detection) registra las solicitudes y los resultados. El worker del outbox llama al motor a través del puerto `ImageAnalyzer`.
- Red interna y token de servicio. Sin exposición pública.

## Alternativas consideradas
- **IA dentro del backend:** acopla las dependencias y el despliegue, e infla la imagen del API. Rechazada.
- **Motor con su propia base de datos y una cola:** más infraestructura sin beneficio en el piloto. Rechazada por ahora.
- **Inferencia en el navegador:** depende del dispositivo (gama baja) y expone el modelo. Rechazada.

## Consecuencias
+ Escalado y hardware independientes. Se puede sustituir el modelo sin tocar el backend.
+ El flujo ciudadano no depende de que el motor esté disponible.
− Latencia de red y una URL prefirmada de vida corta que hay que gestionar.

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Versión inicial |
| 2026-11-17 | **Aceptado** | Aceptación formal por el responsable del proyecto (puerta G1), sin objeciones. |
