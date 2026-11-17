# Registro de decisiones arquitectónicas (ADR)

Convención: cada ADR conserva su sección **Historial** con fecha, estado y motivo de cada cambio. Un ADR no se borra: si se sustituye, se marca como `Sustituido por ADR-XXXX`.

| ADR | Título | Estado | Última actualización |
|---|---|---|---|
| [0001](0001-modular-monolith-hexagonal.md) | Monolito modular con arquitectura hexagonal | **Aceptado** (G1) | 2026-11-17 |
| [0002](0002-report-vs-critical-point.md) | Separar Reporte de Punto crítico | **Aceptado** (Q-1) | 2026-11-17 |
| [0003](0003-ai-engine-separate-stateless-service.md) | Motor de IA como servicio separado y sin estado | **Aceptado** (G1) | 2026-11-17 |
| [0004](0004-postgres-outbox-no-broker.md) | Outbox en PostgreSQL en lugar de un broker | **Aceptado** (G1) | 2026-11-17 |
| [0005](0005-postgis-srid-strategy.md) | Estrategia PostGIS y SRID | **Aceptado** (G1) | 2026-11-17 |
| [0006](0006-s3-compatible-object-storage.md) | Almacenamiento S3-compatible (MinIO no recomendado) | **Aceptado** (G1) | 2026-11-17 |
| [0007](0007-detector-model-licensing.md) | Licencia del modelo de detección | **Aceptado** (DP-4) | 2026-11-17 |
| [0008](0008-authentication-model.md) | Modelo de autenticación | **Aceptado** (G1) | 2026-11-17 |
| [0009](0009-two-frontend-apps.md) | Dos aplicaciones frontend | **Aceptado** (G1) | 2026-11-17 |
| [0010](0010-map-data-delivery.md) | Entrega de datos al mapa | **Aceptado** (G1) | 2026-11-17 |
| [0011](0011-photo-privacy-pipeline.md) | Tubería de privacidad de fotografías | **Aceptado con condiciones** (Q-3) | 2026-11-17 |
| [0012](0012-project-license.md) | Licencia del proyecto | **Aceptado** (DP-3) | 2026-11-17 |
| [0013](0013-low-cost-deployment-test.md) | Prueba de despliegue económica | Propuesto (etapa 0 autorizada; DP-6 aplazada) | 2026-11-17 |
| [0014](0014-basemap-self-hosted-pmtiles.md) | Mapa base autoalojado con Protomaps/PMTiles | **Aceptado** (DP-9) | 2026-11-17 |

Puerta G1 superada el 2026-11-17: todos los ADR técnicos aceptados. Solo ADR-0013 sigue propuesto (pendiente de DP-6).
