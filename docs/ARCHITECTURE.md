# Arquitectura técnica — EcoVision Medellín

**Fase:** 1 · **Estado:** revisión 2. Dirección general aprobada por el responsable el 2026-11-17; quedan decisiones pendientes (REQUIREMENTS_ANALYSIS §0.2) · **Fecha:** 2026-11-17
Documentos relacionados: `DOMAIN_MODEL.md`, `DATABASE_DESIGN.md`, `API_DESIGN.md`, `adr/`, `REQUIREMENTS_ANALYSIS.md`, `EXTERNAL_SOURCES.md`, `PRIVACY_COMPLIANCE.md`.

---

## 1. Vista general

```
                ┌───────────────────────┐     ┌──────────────────────┐
 Ciudadano ───► │  citizen-web (PWA)    │     │  admin-web (SPA)     │ ◄─── Moderador / Admin / Organización
                │  React+TS+Tailwind    │     │  React+TS+Tailwind   │
                │  MapLibre             │     │  MapLibre            │
                └──────────┬────────────┘     └──────────┬───────────┘
                           │ HTTPS /api/v1               │ HTTPS /api/v1/admin (cookie de sesión)
                ┌──────────▼─────────────────────────────▼───────────┐
                │ reverse proxy (TLS, límites de tamaño/frecuencia,  │
                │ archivos estáticos)                                │
                └──────────┬─────────────────────────────────────────┘
                           │
        ┌──────────────────▼──────────────────────────┐        ┌───────────────────────────┐
        │  backend (monolito modular, FastAPI)        │        │ ai-engine (servicio sin   │
        │  ┌───────────┐ ┌──────────┐ ┌───────────┐   │  HTTP  │ estado)                   │
        │  │ identity  │ │ reports  │ │validation │   │ ─────► │ PyTorch + OpenCV          │
        │  ├───────────┤ ├──────────┤ ├───────────┤   │(worker)│ POST /v1/analyses         │
        │  │ geospatial│ │monitoring│ │intervent. │   │        │ sin BD, lee imagen por    │
        │  ├───────────┤ ├──────────┤ ├───────────┤   │        │ URL prefirmada            │
        │  │ detection │ │analytics │ │notific.   │   │        └─────────────┬─────────────┘
        │  ├───────────┤ └──────────┘ └───────────┘   │                      │
        │  │environment│   shared: kernel, media,     │                      │
        │  └───────────┘   audit, anti_abuse, outbox  │                      │
        │  procesos: api  |  worker (outbox)          │                      │
        └───────┬─────────────────────┬───────────────┘                      │
                │ SQL                 │ API S3                               │ GET prefirmado
        ┌───────▼────────┐   ┌────────▼─────────────────────────────────────▼┐
        │ PostgreSQL     │   │ Almacenamiento de objetos S3-compatible       │
        │ + PostGIS      │   │ buckets: media-private, media-public,         │
        │ (schema/módulo)│   │          tiles, environmental                 │
        └────────────────┘   └───────────────────────────────────────────────┘
```

**Unidades desplegables en el MVP:** `citizen-web`, `admin-web` (estáticos), `backend-api`, `backend-worker` (misma imagen, otro punto de entrada), `postgres`, `object-storage`, `reverse-proxy`. **Desde la fase 5:** `ai-engine`.

## 2. Decisiones principales y su justificación

| Decisión | Por qué encaja en EcoVision | ADR |
|---|---|---|
| **Monolito modular** con arquitectura hexagonal | Equipo pequeño y un dominio todavía en descubrimiento (piloto). Un solo despliegue, transacciones ACID entre módulos y límites de módulo explícitos para poder extraer servicios si alguna vez hace falta. | 0001 |
| **Separar Reporte de Punto crítico** | Permite modelar duplicados, varios reportes sobre un mismo lugar, intervenciones y reincidencia sin contradicciones. | 0002 |
| **Motor de IA como servicio sin estado separado** | Dependencias pesadas (PyTorch, CUDA) aisladas del backend, escalado y hardware independientes (GPU opcional), y modelo intercambiable. | 0003 |
| **Outbox en PostgreSQL** en vez de broker de mensajes | El volumen del piloto no justifica operar Redis, RabbitMQ o Celery. El outbox garantiza consistencia entre el commit y el efecto asíncrono. | 0004 |
| **PostGIS**: `geometry(…,4326)` + `geography` para distancias | Consultas de intersección rápidas y distancias en metros correctas. Los datos oficiales llegan en EPSG:9377 y se reproyectan al importar. | 0005 |
| **Almacenamiento de objetos S3-compatible** detrás de un puerto | MinIO Community ya no se distribuye en binarios ni imágenes. La API S3 permite cambiar de proveedor sin tocar el dominio. | 0006 |
| **Licencia del detector** | Ultralytics YOLO (AGPL-3.0) queda excluido. Se evalúan RF-DETR Nano a Large (principal; Apache-2.0 en código y pesos, verificado) y D-FINE con pesos entrenados solo con COCO. | 0007 (aceptado) |
| **Licencia del proyecto** | Apache-2.0 para el código, CC BY 4.0 para la documentación, licencia por artefacto para datos y modelos. | 0012 (aceptado) |
| **Despliegue de prueba económico** | Local (0) → prueba gratuita solo con datos sintéticos → VPS de precio fijo para el piloto. Sin contratos hasta aprobar presupuesto y responsable legal. | 0013 (propuesto) |
| **Sesiones opacas en cookie** para el personal, **código + token** para reportes anónimos | Más seguro que guardar JWT en `localStorage` en una SPA. Cumple "reportar sin registro". | 0008 |
| **Dos SPA separadas** (ciudadana PWA + administrativa) | El bundle ciudadano queda ligero para móviles de gama baja. Alcance de PWA y CSP independientes. Aplica la separación de experiencias exigida en el documento de UX. | 0009 |
| **Mapa:** GeoJSON por bbox + clustering en el cliente; MVT más adelante | Es suficiente para miles de puntos. Se migra a teselas vectoriales (`ST_AsMVT`) al superar un umbral medido. | 0010 |
| **Fotos**: recodificación, eliminación de EXIF y publicación tras moderación | Protección de rostros, placas y ubicación oculta en los metadatos. | 0011 |

### 2.1 Validación del stack propuesto

| Tecnología | Veredicto | Notas |
|---|---|---|
| Python + FastAPI + Pydantic v2 | ✅ Adoptar | FastAPI solo en el adaptador de entrada (`api/`). Pydantic solo en los esquemas HTTP; el dominio usa dataclasses puras. |
| SQLAlchemy 2.x + Alembic | ✅ Adoptar | Mapeo **imperativo** o modelos ORM separados en `infrastructure/`. El dominio no hereda de `Base`. |
| **GeoAlchemy2** | ➕ Añadir | Tipos `Geometry` y `Geography` para SQLAlchemy. Es la integración estándar. Sin ella habría que escribir SQL crudo para cada operación espacial. |
| PostgreSQL + PostGIS | ✅ Adoptar | Versiones exactas en la fase 2. Verificar que EPSG:9377 está en `spatial_ref_sys` de la versión elegida. |
| React + TypeScript + Vite + Tailwind | ✅ Adoptar | Vite como herramienta de build (el documento no la menciona). |
| MapLibre GL JS | ✅ Adoptar | Mapa base: extracto Protomaps/PMTiles autoalojado (ADR-0014, aceptado). |
| PWA | ✅ Adoptar | Plugin PWA de Vite (por validar). Safari/iOS no soporta Background Sync, así que el reintento es manual con borrador en IndexedDB. |
| PyTorch + OpenCV | ✅ Adoptar en ai-engine | Solo en `ai-engine`, nunca en el backend. |
| YOLO (Ultralytics) | ❌ Excluido por ahora | Licencia AGPL-3.0, incompatible con Apache-2.0 (ADR-0007, ADR-0012). Se sustituye por RF-DETR (Apache-2.0), con D-FINE (pesos solo COCO) como comparación en F5a. |
| **Control de licencias de dependencias** | ➕ Añadir | Comprobación en CI que falla si entra una dependencia con licencia no aprobada (ADR-0007 §6, ADR-0012). |
| Docker + Compose | ✅ Adoptar | Compose para desarrollo y para el piloto en un solo host. |
| GitHub Actions | ✅ Adoptar | Lint, tests, migraciones contra PostGIS real, build de imágenes y auditoría de dependencias. |
| MinIO | ❌ Sustituido por SeaweedFS 4.54 | Ver ADR-0006 y `EXTERNAL_SOURCES.md` §7. |
| Python 3.14 (backend) | ✅ Adoptado en F2 | `uuid.uuid7()` en la biblioteca estándar. Dependencias verificadas con pip-audit sin vulnerabilidades conocidas (2026-11-17). PostgreSQL 18 + PostGIS 3.7. |
| Pytest + Vitest | ✅ Adoptar | Añadir Playwright + axe-core para E2E y accesibilidad automatizada, porque WCAG 2.2 AA es un requisito obligatorio. |
| **Pillow** | ➕ Añadir | Validar, recodificar y redimensionar imágenes en el backend. Es necesaria para eliminar EXIF y neutralizar archivos maliciosos. |
| **GDAL / ogr2ogr** (solo en herramientas de importación) | ➕ Añadir | Importación y reproyección de límites territoriales. Se ejecuta en un contenedor de herramientas, no en runtime. |

Descartado por ahora (ver ADRs): Celery, Redis, Kafka, Keycloak, Kubernetes, microservicios y PostGIS raster.

## 3. Arquitectura hexagonal: estructura de un módulo

```
backend/
  src/ecovision/
    shared/
      kernel/        # EntityId (UUIDv7), Clock, DomainEvent, errores base, Result
      application/   # puertos transversales: UnitOfWork, EventBus, Clock
      media/         # MediaObject, puertos ObjectStorage e ImageProcessor
      audit/         # AuditEntry, puerto AuditLog
      anti_abuse/    # puertos RateLimiter y ChallengeVerifier; política de abuso
      outbox/        # tabla y despachador
      infrastructure/# sesión SQLAlchemy, UoW, adaptadores S3/Pillow, configuración
    modules/
      <module>/
        domain/          # entidades, objetos de valor, eventos, políticas. Python puro.
        application/
          ports/         # interfaces (Protocol) que el módulo necesita
          use_cases/     # un caso de uso = una clase/función con un método execute
          facade.py      # API pública del módulo para otros módulos (DTOs inmutables)
        infrastructure/  # repositorios SQLAlchemy, adaptadores externos
        api/             # routers FastAPI, esquemas Pydantic, mapeo HTTP↔caso de uso
    bootstrap/
      container.py     # composition root: inyecta adaptadores en casos de uso
      api.py           # crea la app FastAPI y monta los routers
      worker.py        # bucle del despachador del outbox
  migrations/          # Alembic (un solo historial)
  tests/
    unit/              # dominio y casos de uso con adaptadores falsos en memoria
    integration/       # repositorios contra PostGIS real
    api/               # contratos HTTP
ai-engine/
  src/ecovision_ai/
    domain/            # Detection, QualityReport, ModelInfo
    application/       # AnalyzeImage, puertos Detector y ImageFetcher
    infrastructure/    # adaptador del modelo (PyTorch), preprocesado OpenCV
    api/               # FastAPI: /v1/analyses, /health, /v1/model
frontend/
  citizen-web/
  admin-web/
  packages/ui/         # componentes accesibles compartidos (botones, estados, tipografía)
  packages/api-client/ # cliente tipado generado desde el OpenAPI del backend
infra/
  compose/ , proxy/ , tools/ (ogr2ogr, importación de territorios)
docs/
```

### 3.1 Reglas de dependencia (verificables)

1. `domain/` no importa nada fuera de la biblioteca estándar y de `shared/kernel`. **Prohibido** importar FastAPI, SQLAlchemy, Pydantic, boto3, Pillow o torch.
2. `application/` importa `domain/` y sus propios `ports/`, nunca `infrastructure/`.
3. Un módulo solo puede importar de otro módulo su `application/facade.py` y sus DTOs o eventos públicos. Nunca su dominio, repositorios ni tablas.
4. `infrastructure/` y `api/` dependen hacia adentro. Solo `bootstrap/` conoce todas las implementaciones.
5. Excepción explícita: **Analytics** puede leer tablas de otros módulos a través de **vistas SQL de solo lectura** versionadas en migraciones (patrón *read model*). No escribe en tablas ajenas.

Las reglas 1-3 se verifican en CI con **import-linter**. Es una dependencia de desarrollo que cuesta unas pocas líneas de configuración y evita que la arquitectura se erosione sin que nadie lo note.

## 4. Módulos: responsabilidades y límites

| Módulo (paquete) | Responsabilidad | No es responsable de | MVP |
|---|---|---|---|
| **identity** | Usuarios del personal, organizaciones, roles, permisos con alcance territorial, sesiones y autenticación. | Identidad de quien reporta de forma anónima (es un token del reporte). | ✅ |
| **community_reports** (`reports`) | Recepción del reporte ciudadano, catálogo de categorías, código público, decisiones de moderación (aceptar, rechazar, duplicado, pedir información) y su historial. Sugerencia de duplicados entre reportes. | Ciclo de vida del lugar (eso es monitoring). | ✅ |
| **community_validation** (`validation`) | Registro individual de confirmaciones ciudadanas ("sigue ahí", "parece limpio", foto reciente), reglas antiabuso por objetivo y resumen de validaciones. | Cambiar estados (nunca lo hace). | ✅ |
| **detection** | Solicitar análisis de imágenes, registrar resultados versionados (modelo y versión), calidad de imagen y, más adelante, comparación antes/después. Puerto `ImageAnalyzer`. | Decidir estados o confirmar puntos. | Fase 5 |
| **geospatial** | Jerarquía territorial versionada, localización punto→territorio, cobertura (`reporting_enabled`), política de ubicación pública aproximada, importación de límites y catálogo de fuentes de datos. | Consultas de proximidad sobre datos de otros módulos (cada repositorio consulta sus propias tablas con PostGIS). | ✅ |
| **environmental** | Capas e indicadores ambientales externos por territorio y periodo (p. ej., cobertura vegetal desde Sentinel-2). Documenta licencia y vigencia de cada capa. | Detectar basura (imposible con esas resoluciones). | Fase 6 |
| **monitoring** | Agregado **CriticalPoint**: apertura desde reportes aceptados, máquina de estados (confirmado → intervención → verificación de limpieza → solucionado → reabierto), reincidencia y línea de tiempo histórica. | Datos de la intervención (eso es interventions). | ✅ |
| **interventions** | Registro de intervenciones sobre un punto crítico: responsable u organización, fechas, evidencia antes/después, estado y observaciones. | Declarar solucionado el punto (lo hace monitoring tras la verificación). | ✅ mínimo |
| **notifications** | Envío de mensajes por los canales definidos, plantillas, reintentos y suscripciones. | Decidir *cuándo* notificar: reacciona a eventos. | Fase 7 |
| **analytics** | Indicadores con definición explícita, series temporales y normalización por población o área. Proyecciones de solo lectura. | Escribir datos de negocio. | Básico en el MVP (dashboard) |

**Componentes compartidos** (no son módulos de dominio y evitan duplicar responsabilidades):
- `shared/media`: reportes, validaciones e intervenciones adjuntan fotos. Un único componente gestiona almacenamiento, validación, recodificación, hash, visibilidad y moderación de la imagen.
- `shared/audit`: registro de auditoría append-only para todas las acciones administrativas.
- `shared/anti_abuse`: límites de frecuencia, idempotencia y desafío antibots.
- `shared/outbox`: publicación fiable de eventos hacia procesos asíncronos.

## 5. Puertos y adaptadores

| Puerto (interfaz en `application/ports`) | Módulo | Adaptador inicial | Alternativas futuras |
|---|---|---|---|
| `ReportRepository`, `CriticalPointRepository`, … | cada módulo | SQLAlchemy + GeoAlchemy2 | — |
| `UnitOfWork` | shared | Sesión SQLAlchemy (una transacción por caso de uso) | — |
| `EventBus` (in-process) | shared | Despachador síncrono en memoria dentro de la UoW | — |
| `OutboxPublisher` | shared | Tabla `shared.outbox` en la misma transacción | Broker externo si el volumen lo exige |
| `ObjectStorage` | media | Cliente S3 (boto3 o similar) | Cualquier proveedor S3 |
| `ImageProcessor` | media | Pillow: verificar, recodificar, quitar EXIF, miniaturas, hash perceptual | Desenfoque automático de rostros y placas (modelo) |
| `ImageAnalyzer` | detection | Cliente HTTP hacia `ai-engine` | Otro motor u otro modelo |
| `TerritoryLocator` | geospatial (facade) | Consulta PostGIS `ST_Covers` | — |
| `TerritorySource` | geospatial | Importador GeoJSON/ArcGIS REST (herramienta) | WFS u otra fuente oficial |
| `PasswordHasher` | identity | Argon2id | — |
| `SessionStore` | identity | Tabla `identity.sessions` (token hasheado) | — |
| `RateLimiter` | anti_abuse | Contadores en PostgreSQL + límites en el proxy | Redis si hay varias instancias con carga alta |
| `ChallengeVerifier` | anti_abuse | Desafío *proof-of-work* sin interacción, accesible (candidato a evaluar) | — |
| `Notifier` | notifications | (fase 7) según el canal elegido | — |
| `EnvironmentalDataProvider` | environmental | (fase 6) Copernicus STAC/OData o USGS M2M | — |
| `Clock`, `IdGenerator` | shared | Reloj del sistema y UUIDv7 | Falsos en tests |

**Puertos de entrada:** routers FastAPI (`api/`), comandos CLI (importación de territorios, creación del primer admin) y handlers del worker (outbox).

## 6. Flujos de comunicación

### 6.1 Entre módulos

- **Síncrono in-process (consulta):** un módulo llama a la *facade* de otro, p. ej. `reports` → `geospatial.locate(point)` al recibir un reporte.
- **Eventos in-process dentro de la misma transacción:** para la consistencia entre módulos del monolito. Ejemplo: `ReportAccepted` → monitoring abre o vincula el `CriticalPoint` en la misma UoW. Si algo falla, se hace rollback completo.
- **Outbox (asíncrono, fuera de la transacción):** para efectos externos o lentos, como el análisis de IA, las notificaciones y la generación de miniaturas. El evento se escribe en `shared.outbox` en el mismo commit y el worker lo procesa con `SELECT … FOR UPDATE SKIP LOCKED`, reintentos con backoff y handlers idempotentes.

### 6.2 Flujo: enviar reporte (crítico)

```
citizen-web
  1. Borrador en IndexedDB (categoría, foto comprimida en el cliente, ubicación)
  2. Desafío antibots resuelto en segundo plano
  3. POST /api/v1/reports (multipart, Idempotency-Key)
backend-api
  4. anti_abuse: límite de frecuencia (IP hasheada + dispositivo), verificación del desafío, idempotencia
  5. media: verificar bytes mágicos, tamaño y píxeles máximos → decodificar → recodificar sin EXIF → sha256 + pHash
     → guardar el original saneado en media-private (visibilidad PRIVATE, moderación PENDING)
  6. geospatial.locate(point) → barrio vigente y comprobación de cobertura
  7. reports.SubmitReport: crea Report(RECEIVED), código público, hash del reporter_token, ubicación pública aproximada
  8. Commit único: report + media + historial + outbox(ReportSubmitted)
  9. 201 {public_code, reporter_token, status}
backend-worker (asíncrono)
 10. ReportSubmitted → detection.RequestAnalysis (desde la fase 5) → POST ai-engine /v1/analyses (URL prefirmada)
 11. Resultado → detection guarda ImageAnalysis → evento ImageAnalysisCompleted (solo informativo para el moderador)
```

### 6.3 Flujo: moderación y ciclo de vida del punto

```
Moderador → POST /admin/reports/{id}/decisions {ACCEPT, critical_point: new|existing_id}
  reports: UNDER_REVIEW → ACCEPTED ; evento ReportAccepted (in-process)
  monitoring: abre CriticalPoint(CONFIRMED) o vincula; si el punto estaba RESOLVED → reabre (recurrence_count+1)
  media: el moderador aprueba la foto → se genera la derivada pública en media-public
Organización/Moderador → POST /admin/interventions (planificada) → /start
  interventions: IN_PROGRESS ; evento InterventionStarted → monitoring: CONFIRMED → IN_INTERVENTION
  → /complete (exige al menos 1 foto AFTER) ; evento InterventionCompleted
  → monitoring: IN_INTERVENTION → CLEANUP_PENDING_VERIFICATION
Moderador → POST /admin/critical-points/{id}/cleanup-verification {APPROVED|REJECTED}
  APPROVED → RESOLVED (verde) ; REJECTED → CONFIRMED (rojo)
Ciudadanos → validaciones "sigue ahí" / "parece limpio": se suman como evidencia visible para el moderador; nunca cambian el estado.
```

### 6.4 Backend ↔ ai-engine

- Contrato HTTP versionado (`/v1`). El backend envía `{analysis_id, image_url (prefirmada, TTL corto), requested_tasks}` y el motor responde `{model, model_version, quality, detections[], timings}`.
- `ai-engine` **no tiene base de datos ni credenciales de escritura**. Solo lee la imagen por URL prefirmada. El registro de resultados lo hace `detection` en el backend.
- La comunicación es interna: red Docker privada y token de servicio, sin exposición pública.
- Timeouts y reintentos los gestiona el worker. Si el motor no está disponible, el análisis queda `FAILED` reintentable y el flujo ciudadano no se ve afectado.

## 7. Diseño geoespacial

- **Jerarquía:** `METRO_AREA` (Valle de Aburrá) → `MUNICIPALITY` → `COMMUNE` (comuna o corregimiento) → `NEIGHBORHOOD` (barrio o vereda). Tabla única `geo.territories` con `parent_id` y `subtype`, versionada con `valid_from`/`valid_to`. Una nueva versión oficial de límites no reescribe la historia: cada reporte conserva el `territory_id` asignado en su momento.
- **Asignación:** `ST_Covers(neighborhood.geom, point)` sobre los territorios vigentes. Si un punto cae en un hueco o borde entre polígonos, se usa el más cercano dentro de una tolerancia **[H]** y la incidencia se registra para revisión.
- **Proximidad y duplicados:** `ST_DWithin(a.location::geography, b.location::geography, :radius_m)` con índice GIST funcional sobre `(location::geography)`.
- **Concentración:** en el MVP, capa *heatmap* de MapLibre en el cliente. En el panel (fase 7), `ST_ClusterDBSCAN` y agregados por territorio normalizados.
- **Expansión territorial:** añadir municipios o barrios = importar polígonos + activar `reporting_enabled`. Sin cambios de código.
- **Fuentes:** solo polígonos oficiales documentados en `geo.data_sources`. No se dibujan límites a mano (ver `EXTERNAL_SOURCES.md` §1).
- **Ubicación pública:** el punto exacto solo lo ven los moderadores. Al público se le muestra `public_location`, calculada con una política configurable (p. ej., ajuste a una cuadrícula de N m **[H]**, Q-15).

## 8. Inteligencia artificial (ai-engine)

```
Imagen (URL prefirmada)
  → ImageFetcher (tamaño máximo, timeout)
  → Preprocess (OpenCV): decodificar, orientar, redimensionar, métricas de calidad (desenfoque por varianza del Laplaciano, brillo, resolución)
  → Detector (puerto): modelo elegido según ADR-0007 → [clase, confianza, bbox normalizada]
  → Postprocess: umbral por clase [H], agregación "acumulación probable" + confianza global
  → Respuesta con model_name, model_version y dataset_version
```

- **Comparación antes/después (experimental):** solo cuando dos fotos de un mismo punto pasan una comprobación de "misma escena" (emparejamiento de características y homografía con OpenCV). La salida se limita a "cambio detectado, con confianza X" y es **advisory**. Nunca declara una limpieza exitosa.
- **Gobernanza del modelo:** cada resultado guarda la versión del modelo. Las métricas se evalúan contra un conjunto de prueba local congelado. Ninguna salida de la IA se muestra al ciudadano como un hecho; en el panel se etiqueta como "Sugerencia automática".
- **Modo sombra** (fase 5a): resultados visibles solo para moderadores, para medir la utilidad real antes de usarlos en la priorización.

## 9. Seguridad y privacidad

| Amenaza / requisito | Control |
|---|---|
| Control de acceso | RBAC con alcance territorial: `ADMIN`, `MODERATOR` (por territorio), `ORG_OPERATOR` (interventions de su organización), `ANALYST` (solo lectura). La autorización se comprueba en el caso de uso, no solo en el router. |
| Autenticación del personal | Email + contraseña con Argon2id, sesión opaca en cookie `HttpOnly; Secure; SameSite=Strict`, token CSRF en operaciones mutables, expiración por inactividad, bloqueo progresivo ante fallos y TOTP obligatorio para `ADMIN` (fase 4). |
| Reportes anónimos | `public_code` no secuencial (consulta pública) + `reporter_token` aleatorio de 256 bits que se devuelve una sola vez. En la base de datos solo se guarda su hash. |
| Validación de archivos | Lista blanca por bytes mágicos (JPEG, PNG, WebP), tamaño máximo, límite de píxeles (protección contra *decompression bombs*), decodificación completa y **recodificación** (elimina EXIF/XMP, incluido el GPS, y neutraliza archivos políglotas). Los nombres de archivo nunca vienen del usuario. |
| Protección de fotos | Bucket privado por defecto. El público solo accede a derivadas aprobadas. Los moderadores ven las originales mediante URL prefirmada de TTL corto. Desenfoque de rostros y placas: manual en el MVP, asistido en una fase posterior. |
| Spam y automatización | Límites por IP hasheada y por dispositivo (proxy + aplicación), `Idempotency-Key`, desafío *proof-of-work* sin interacción (sin CAPTCHA visual, por accesibilidad), detección de imágenes repetidas (sha256 + pHash) y moderación obligatoria. |
| Duplicados | Candidatos sugeridos por proximidad + ventana temporal + estado abierto. La decisión es siempre humana. |
| Auditoría | `audit.audit_log` append-only (el rol de la aplicación no tiene `UPDATE`/`DELETE`), con actor, acción, recurso, estado anterior y posterior, request-id. Historial de estados por agregado. |
| Datos personales (Ley 1581/2012) | Minimización: no se piden datos personales para reportar. Las IP se guardan solo como hash con sal rotativa y retención corta **[H]**. Inventario, obligaciones y criterios go/no-go en `PRIVACY_COMPLIANCE.md` (responsable del tratamiento pendiente, DP-5). **Ningún dato personal real antes de cumplir esos criterios.** |
| Residuos peligrosos | Advertencia de seguridad obligatoria y aviso de que EcoVision no es un canal de emergencias en la categoría especial (RN-27, RN-28). |
| Geolocalización responsable | Permiso solicitado en contexto, alternativa manual, ubicación pública aproximada y nunca se guarda la ubicación del ciudadano que *consulta* el mapa. |
| Videovigilancia | **Fuera de alcance.** No se integran cámaras privadas ni CCTV sin autorización expresa. |
| Transporte y cabeceras | TLS, HSTS, CSP estricta por app, `X-Content-Type-Options` y CORS limitado a los orígenes propios. |
| Secretos | Variables de entorno o gestor de secretos. Nunca en el repositorio. Escaneo de secretos en CI. |
| Dependencias | Auditoría en CI (`pip-audit`, `npm audit` o equivalente) y versiones fijadas. |

## 10. Calidad, pruebas y operación

- **Pruebas:** dominio al 100 % en las reglas de negocio con tests unitarios puros; casos de uso con adaptadores en memoria; repositorios contra PostGIS real (servicio de CI); contratos de API; E2E del recorrido prioritario con Playwright + axe-core en un viewport móvil.
- **CI (GitHub Actions):** lint y formato, type-check (mypy o pyright, `tsc`), import-linter, tests, `alembic upgrade head` sobre una base vacía, build de imágenes, auditoría de dependencias, **control de licencias** y escaneo de secretos.
- **Observabilidad mínima:** logs JSON con `request_id`, `/health` y `/ready`, métricas básicas del outbox (pendientes y fallidos).
- **Copias de seguridad:** `pg_dump` diario más versionado del bucket. Restauración probada antes del piloto.
- **Rendimiento ciudadano:** presupuesto de bundle inicial **[H]** (p. ej., < 200 KB gzip sin el mapa; el mapa se carga de forma diferida) y compresión de la foto en el cliente.

## 10.1 Despliegue

Según ADR-0013: **etapa 0** local con Docker Compose (coste 0); **etapa 1** prueba remota en un plan gratuito sin cargos, **solo con datos sintéticos**; **etapa 2** piloto en un único VPS de precio fijo con el mismo `docker compose`, solo tras resolver el responsable del tratamiento (PRIVACY_COMPLIANCE §6) y aprobar el presupuesto. No se usan servicios propietarios en el núcleo, para que otras comunidades puedan replicar el despliegue.

**Proxy (T-3.11):** Caddy en `infra/proxy` sirve la PWA, `/api` y `/tiles` (solo lectura) desde un único origen, con límite de 12 MB, CSP estricta y HTTPS automático cuando se define `SITE_ADDRESS`. **IP real del cliente (límites por IP, T-2.12):** uvicorn arranca con `--proxy-headers --forwarded-allow-ips=172.30.57.10` (IP fija de Caddy en la red de compose). Así `request.client.host` es la IP del ciudadano y no la del proxy. Nunca se debe confiar en `X-Forwarded-For` de cualquier origen (`*`), porque el cliente podría falsificarlo. Si la IP no se conoce, el login limita por cuenta y nunca usa un contador común.

## 11. Escalabilidad prevista (sin implementarla ahora)

| Señal | Respuesta |
|---|---|
| Más de ~10k puntos visibles o latencia de mapa alta | Teselas vectoriales con `ST_AsMVT` y caché (ADR-0010) |
| Outbox con atraso sostenido | Más workers (SKIP LOCKED lo permite) y después un broker |
| Varias instancias de la API | Limitador de frecuencia en un almacén compartido |
| IA lenta | GPU o réplicas de `ai-engine` (sin estado) |
| Tablas de reportes o auditoría muy grandes | Particionado por tiempo |
| Un módulo con requisitos de despliegue propios | Extraerlo como servicio: su facade y sus eventos ya son el contrato |
