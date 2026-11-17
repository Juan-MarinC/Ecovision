# Diseño de base de datos — EcoVision Medellín

**Fase:** 1 · **Estado:** propuesta para revisión · **Fecha:** 2026-11-17
Motor: PostgreSQL + PostGIS (versiones exactas a fijar en fase 2). Extensiones: `postgis`, `citext`, `pgcrypto` (si hace falta `gen_random_bytes`).

---

## 1. Principios

1. **Un schema por módulo**: `identity`, `geo`, `media`, `reports`, `validation`, `detection`, `monitoring`, `interventions`, `notifications`, `environmental`, `analytics`, `shared`, `audit`. Hace visibles los límites y permite permisos por schema.
2. **Claves primarias** `uuid` generadas en la aplicación (**UUIDv7**, ordenables por tiempo, buen comportamiento en índices B-tree). Las tablas de historial y log usan `bigint generated always as identity`.
3. **Claves foráneas entre schemas permitidas** para mantener la integridad referencial (son datos de un mismo sistema), pero **el código no hace JOIN entre módulos** en los casos de uso de escritura. Analytics usa vistas.
4. **Fechas** en `timestamptz` (UTC). La zona `America/Bogota` solo se aplica en la presentación y en los cortes diarios de analytics.
5. **Enumeraciones** como `text` + `CHECK`, no `ENUM` de PostgreSQL. Así se puede migrar sin `ALTER TYPE` bloqueante.
6. **Geometrías** en SRID 4326. Puntos: `geometry(Point,4326)`. Polígonos: `geometry(MultiPolygon,4326)`. Distancias en metros con un cast a `geography`, respaldado por un índice funcional.
7. **Concurrencia optimista**: columna `version int` en las raíces de agregado mutables.
8. **Sin borrado físico** de datos de negocio. Los estados terminales y los historiales son append-only.

## 2. Diagrama de entidades (resumen)

```
geo.data_sources 1──* geo.territories (self parent_id 1──*)
geo.territories 1──* reports.reports *──0..1 monitoring.critical_points
geo.territories 1──* monitoring.critical_points
reports.reports 1──* reports.report_media *──1 media.media_objects
reports.reports 1──* reports.report_status_history
reports.reports 0..1──* reports.reports (duplicate_of)
reports.waste_categories 1──* reports.reports
monitoring.critical_points 1──* monitoring.critical_point_status_history
monitoring.critical_points 1──* monitoring.cleanup_verifications
monitoring.critical_points 1──* interventions.interventions
interventions.interventions 1──* interventions.intervention_media *──1 media.media_objects
interventions.interventions 1──* interventions.intervention_status_history
validation.validations *──1 (reports.reports | monitoring.critical_points)   [polimórfica, ver §4.5]
validation.validations *──0..1 media.media_objects
detection.image_analyses *──1 media.media_objects ; image_analyses 1──* detection.detections
identity.users 1──* identity.user_roles *──1 identity.roles ; user_roles *──0..1 geo.territories
identity.organizations 1──* identity.user_roles ; organizations 1──* interventions.interventions
identity.users 1──* identity.sessions
```

## 3. Tablas del MVP

### 3.1 `geo`

**`geo.data_sources`**

| Columna | Tipo | Restricciones |
|---|---|---|
| id | uuid | PK |
| name | text | NOT NULL |
| publisher | text | NOT NULL |
| url | text | NOT NULL |
| license | text | NULL (desconocida = NULL) |
| license_verified | boolean | NOT NULL DEFAULT false |
| retrieved_at | timestamptz | NOT NULL |
| notes | text | |

**`geo.territories`**

| Columna | Tipo | Restricciones |
|---|---|---|
| id | uuid | PK |
| level | text | NOT NULL CHECK (level IN ('METRO_AREA','MUNICIPALITY','COMMUNE','NEIGHBORHOOD')) |
| subtype | text | p. ej. 'barrio','vereda','comuna','corregimiento' |
| parent_id | uuid | FK → geo.territories(id). NULL permitido en METRO_AREA y, mientras no haya una fuente verificada del polígono del Valle de Aburrá, también en MUNICIPALITY (implementado en la migración 0002) |
| official_code | text | NOT NULL (p. ej. '0504') |
| name | text | NOT NULL |
| geom | geometry(MultiPolygon,4326) | NOT NULL, CHECK (ST_IsValid(geom)) |
| source_id | uuid | FK → geo.data_sources NOT NULL |
| source_feature_id | text | id del objeto en la fuente |
| source_updated_at | date | fecha declarada por la fuente |
| valid_from | timestamptz | NOT NULL |
| valid_to | timestamptz | NULL = vigente |
| reporting_enabled | boolean | NOT NULL DEFAULT false |

Índices (migración 0002): `GIST (geom)` y `GIST ((geom::geography))`, ambos `WHERE valid_to IS NULL` · `UNIQUE (level, parent_id, official_code, valid_from) NULLS NOT DISTINCT` · único parcial `(level, parent_id, official_code) WHERE valid_to IS NULL` (nunca dos versiones vigentes) · `btree (parent_id)`.
Versionado: la versión vigente se identifica por nivel + código + fuente. Si cambian el nombre, la geometría o el padre, se cierra la anterior y se inserta otra, que conserva `reporting_enabled`.
Nota: `official_code` solo es único dentro de su nivel y su municipio padre. Al expandirse a otros municipios se usará el código compuesto (DIVIPOLA del municipio + código local).

### 3.2 `media`

**`media.media_objects`**

| Columna | Tipo | Restricciones |
|---|---|---|
| id | uuid | PK |
| kind | text | CHECK IN ('ORIGINAL_SANITIZED','PUBLIC_DERIVATIVE','THUMBNAIL') |
| parent_id | uuid | FK → media.media_objects (derivadas) |
| bucket | text | NOT NULL |
| object_key | text | NOT NULL, generado por el servidor |
| mime_type | text | CHECK IN ('image/jpeg','image/png','image/webp') |
| size_bytes | integer | CHECK > 0 |
| width, height | integer | |
| sha256 | bytea | NOT NULL |
| phash | bigint | NULL |
| visibility | text | CHECK IN ('PRIVATE','PUBLIC') DEFAULT 'PRIVATE' |
| moderation_status | text | CHECK IN ('PENDING','APPROVED','REJECTED') DEFAULT 'PENDING' |
| moderated_by | uuid | FK → identity.users |
| moderated_at | timestamptz | |
| uploaded_at | timestamptz | NOT NULL |
| retention_until | timestamptz | NULL (política pendiente, Q-14) |

Índices: `UNIQUE (bucket, object_key)` · `btree (sha256)` · `btree (phash)` (la búsqueda por distancia de Hamming se hace en la aplicación sobre los candidatos recientes) · `btree (moderation_status) WHERE moderation_status = 'PENDING'`.

### 3.3 `reports`

**`reports.waste_categories`**: `code text PK`, `name_es text NOT NULL`, `help_es text NOT NULL` (ejemplos que se muestran al ciudadano), `icon text`, `handling text CHECK IN ('STANDARD','SPECIAL') NOT NULL`, `safety_warning_es text NULL` (obligatorio si `handling='SPECIAL'`, `CHECK (handling <> 'SPECIAL' OR safety_warning_es IS NOT NULL)`), `moderation_priority smallint NOT NULL DEFAULT 0`, `precedence smallint NOT NULL UNIQUE` (regla de DOMAIN_MODEL §2.1.1), `sort_order smallint`, `active boolean DEFAULT true`.
Datos iniciales (decisiones Q-2 y DP-1), cargados por una migración: `ACCUMULATED_WASTE` "Basura acumulada", `CONSTRUCTION_DEBRIS` "Escombros y residuos de construcción", `BULKY_WASTE` "Muebles y residuos voluminosos", `SPECIAL_HAZARDOUS` "Residuos peligrosos o especiales" (SPECIAL), `OTHER_WASTE` "Otros residuos".

**`reports.reports`**

| Columna | Tipo | Restricciones |
|---|---|---|
| id | uuid | PK |
| public_code | text | NOT NULL UNIQUE |
| category_code | text | FK → waste_categories NOT NULL |
| special_subtype | text | NULL; CHECK IN ('ELECTRONIC','BATTERIES','TIRES','CHEMICALS_OILS','MEDICAL_BIOHAZARD','ASBESTOS','UNKNOWN'). Obligatorio con `SPECIAL_HAZARDOUS` (`UNKNOWN` por defecto) y nulo en las demás categorías, validado en el dominio (DP-2) |
| description | text | CHECK (char_length(description) <= 500) |
| location | geometry(Point,4326) | NOT NULL |
| location_source | text | CHECK IN ('GPS','MANUAL','GPS_ADJUSTED') |
| location_accuracy_m | real | NULL |
| public_location | geometry(Point,4326) | NOT NULL |
| territory_id | uuid | FK → geo.territories NOT NULL |
| status | text | CHECK IN ('RECEIVED','UNDER_REVIEW','NEEDS_INFO','ACCEPTED','REJECTED','DUPLICATE') |
| critical_point_id | uuid | FK → monitoring.critical_points |
| duplicate_of_id | uuid | FK → reports.reports |
| info_request_message | text | |
| priority | smallint | NULL (regla pendiente, Q-8) |
| reporter_token_hash | bytea | NOT NULL |
| ai_training_consent_at | timestamptz | NULL = sin consentimiento (DP-7) |
| ai_training_consent_revoked_at | timestamptz | NULL |
| device_hash | bytea | NULL |
| ip_hash | bytea | NULL |
| submitted_at | timestamptz | NOT NULL |
| updated_at | timestamptz | NOT NULL |
| version | integer | NOT NULL DEFAULT 1 |

CHECKs de invariantes: `(status <> 'ACCEPTED' OR critical_point_id IS NOT NULL)`, `(status <> 'DUPLICATE' OR duplicate_of_id IS NOT NULL)`, `(duplicate_of_id IS NULL OR duplicate_of_id <> id)`.
Índices: `GIST (location)` · `GIST ((location::geography))` (proximidad en metros) · `GIST (public_location)` (consultas por bbox del mapa) · `btree (status, submitted_at DESC)` · `btree (territory_id, status)` · `btree (critical_point_id)`.

**`reports.report_media`**: `report_id uuid FK`, `media_id uuid FK UNIQUE`, `role text CHECK IN ('PRIMARY','ADDITIONAL')`, `added_by text CHECK IN ('REPORTER','STAFF')`, `added_at timestamptz`. PK `(report_id, media_id)`. Índice único parcial: `(report_id) WHERE role='PRIMARY'`.

**`reports.report_status_history`**: `id bigint identity PK`, `report_id uuid FK NOT NULL`, `from_status text`, `to_status text NOT NULL`, `actor_type text CHECK IN ('SYSTEM','STAFF','REPORTER')`, `actor_id uuid NULL`, `reason_code text`, `details jsonb`, `occurred_at timestamptz NOT NULL`. Índice `(report_id, occurred_at)`.

### 3.4 `monitoring`

**`monitoring.critical_points`**

| Columna | Tipo | Restricciones |
|---|---|---|
| id | uuid | PK |
| public_code | text | UNIQUE NOT NULL |
| location / public_location | geometry(Point,4326) | NOT NULL |
| territory_id | uuid | FK → geo.territories NOT NULL |
| status | text | CHECK IN ('CONFIRMED','IN_INTERVENTION','CLEANUP_PENDING_VERIFICATION','RESOLVED') |
| recurrence_count | integer | NOT NULL DEFAULT 0 CHECK >= 0 |
| opened_at | timestamptz | NOT NULL |
| resolved_at | timestamptz | |
| last_status_change_at | timestamptz | NOT NULL |
| version | integer | NOT NULL DEFAULT 1 |

Índices: `GIST (location)`, `GIST ((location::geography))`, `GIST (public_location)`, `btree (territory_id, status)`, `btree (status)`.

**`monitoring.critical_point_status_history`**: misma forma que la de reports.
**`monitoring.cleanup_verifications`**: `id uuid PK`, `critical_point_id FK`, `intervention_id uuid FK NULL`, `decision text CHECK IN ('APPROVED','REJECTED')`, `evidence_media_ids uuid[] NOT NULL` (array de referencias inmutables; se valida su existencia en el caso de uso), `notes text`, `verified_by uuid FK users NOT NULL`, `verified_at timestamptz`.

### 3.5 `validation`

**`validation.validations`**

| Columna | Tipo | Restricciones |
|---|---|---|
| id | uuid | PK |
| target_type | text | CHECK IN ('REPORT','CRITICAL_POINT') |
| report_id | uuid | FK → reports.reports NULL |
| critical_point_id | uuid | FK → monitoring.critical_points NULL |
| kind | text | CHECK IN ('STILL_PRESENT','APPEARS_CLEAN','PHOTO_ONLY') |
| media_id | uuid | FK → media.media_objects NULL |
| user_id | uuid | NULL (cuentas ciudadanas pendientes, Q-7) |
| device_hash | bytea | NOT NULL |
| ip_hash | bytea | |
| flagged | boolean | DEFAULT false |
| created_at | timestamptz | NOT NULL |

Polimorfismo resuelto con **dos FK nulables + CHECK** (`(target_type='REPORT') = (report_id IS NOT NULL)` y `num_nonnulls(report_id, critical_point_id) = 1`). Así se conserva la integridad referencial real, cosa que un par genérico `target_id` sin FK no garantiza.
`CHECK (kind <> 'PHOTO_ONLY' OR media_id IS NOT NULL)`.
Índices: `(report_id, created_at DESC)`, `(critical_point_id, created_at DESC)`, `(device_hash, created_at DESC)`. La regla RN-15 (1 por dispositivo/objetivo/tipo cada 24 h) se aplica en el caso de uso con `pg_advisory_xact_lock(hash(device, target))` para evitar carreras.

### 3.6 `interventions`

**`interventions.interventions`**: `id uuid PK`, `critical_point_id FK NOT NULL`, `organization_id uuid FK identity.organizations NULL`, `responsible_name text NULL`, `CHECK (organization_id IS NOT NULL OR responsible_name IS NOT NULL)`, `status text CHECK IN ('PLANNED','IN_PROGRESS','COMPLETED','CANCELLED')`, `planned_date date`, `started_at timestamptz`, `completed_at timestamptz`, `CHECK (completed_at IS NULL OR started_at IS NULL OR completed_at >= started_at)`, `observations text`, `created_by uuid FK users`, `created_at`, `version int`.
Índices: `(critical_point_id, status)`, `(organization_id, status)`.
**`interventions.intervention_media`**: `intervention_id FK`, `media_id FK UNIQUE`, `phase text CHECK IN ('BEFORE','AFTER')`. PK compuesta.
**`interventions.intervention_status_history`**: igual que las demás tablas de historial.

### 3.7 `identity`

- **`identity.users`**: `id uuid PK`, `email citext UNIQUE NOT NULL`, `password_hash text NOT NULL`, `display_name text`, `status text CHECK IN ('ACTIVE','DISABLED')`, `mfa_secret_enc bytea NULL`, `failed_logins smallint DEFAULT 0`, `locked_until timestamptz`, `created_at`, `last_login_at`.
- **`identity.roles`**: `code text PK` ('ADMIN','MODERATOR','ORG_OPERATOR','ANALYST'), `description`.
- **`identity.organizations`**: `id uuid PK`, `name text NOT NULL`, `type text CHECK`, `status text CHECK`, `created_at`.
- **`identity.user_roles`**: `id uuid PK`, `user_id FK`, `role_code FK`, `territory_id uuid FK geo.territories NULL` (NULL = global, solo ADMIN), `organization_id FK NULL`, `granted_by FK users`, `granted_at`, `revoked_at NULL`. Índice `(user_id) WHERE revoked_at IS NULL`.
- **`identity.sessions`**: `id uuid PK`, `user_id FK`, `token_hash bytea UNIQUE NOT NULL`, `csrf_token_hash bytea`, `created_at`, `last_seen_at`, `expires_at`, `revoked_at`, `ip_hash`, `user_agent text`.

### 3.8 `shared` y `audit`

- **`shared.outbox`**: `id bigint identity PK`, `event_id uuid UNIQUE`, `event_type text`, `schema_version smallint`, `aggregate_type text`, `aggregate_id uuid`, `payload jsonb NOT NULL`, `occurred_at`, `available_at`, `attempts smallint DEFAULT 0`, `last_error text`, `processed_at timestamptz NULL`. Índice `(available_at) WHERE processed_at IS NULL`.
- **`shared.idempotency_keys`**: `key uuid`, `scope text`, `request_hash bytea`, `resource_id uuid`, `response_status smallint`, `created_at`, `expires_at`. PK `(scope, key)`.
- **`shared.rate_limit_buckets`**: `bucket_key text`, `window_start timestamptz`, `count integer`. PK `(bucket_key, window_start)`. Se purga periódicamente.
- **`audit.audit_log`**: `id bigint identity PK`, `occurred_at timestamptz NOT NULL`, `actor_type text`, `actor_id uuid`, `action text NOT NULL`, `resource_type text`, `resource_id uuid`, `before jsonb`, `after jsonb`, `request_id text`, `ip_hash bytea`. Índices `(resource_type, resource_id, occurred_at)` y `(actor_id, occurred_at)`. **El rol de la aplicación solo tiene `INSERT` y `SELECT`.**

## 4. Tablas de fases posteriores (borrador, no se migran en el MVP)

- **detection** (fase 5): `image_analyses(id, media_id FK, status, model_name, model_version, dataset_version, quality jsonb, summary jsonb, attempts, error_code, requested_at, completed_at)` con índice `(media_id)` y parcial `(status) WHERE status IN ('PENDING','RUNNING')`; `detections(id, analysis_id FK, label text, confidence numeric(4,3) CHECK 0..1, bbox_x/bbox_y/bbox_w/bbox_h real CHECK 0..1)`; más adelante `image_comparisons`.
- **environmental** (fase 6): `layers(id, source_id FK geo.data_sources, kind, period_start, period_end, resolution_m, object_key /* COG en almacenamiento de objetos */, crs)`; `territory_metrics(territory_id FK, metric_code, period_start, period_end, value numeric, layer_id FK, PK compuesta)`. Los rásters **no** se guardan en PostGIS raster, sino como Cloud-Optimized GeoTIFF en el almacenamiento de objetos. Así la base de datos queda ligera.
- **notifications** (fase 7): `notifications(id, channel, recipient_ref, template_code, payload jsonb, status, attempts, created_at, sent_at)`, `subscriptions(...)`.
- **geo** (fase 7): `territory_population(territory_id, year, population, source_id)` para normalizar indicadores.
- **analytics**: **vistas** (`analytics.v_report_facts`, `v_critical_point_facts`, `v_intervention_facts`) y, cuando el volumen lo justifique, vistas materializadas con refresco programado. Los indicadores de "puntos críticos" se calculan **solo** sobre `monitoring.critical_points`. Los reportes pendientes nunca se cuentan como puntos críticos (RN-31).

## 5. Consultas espaciales clave

```sql
-- Asignación territorial (RN-04)
SELECT id FROM geo.territories
WHERE level = 'NEIGHBORHOOD' AND valid_to IS NULL
  AND ST_Covers(geom, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326))
LIMIT 1;

-- Candidatos a duplicado (RN-09). Usa el índice GIST funcional sobre geography
SELECT id, public_code, ST_Distance(location::geography, :p::geography) AS dist_m
FROM reports.reports
WHERE status IN ('RECEIVED','UNDER_REVIEW','NEEDS_INFO')
  AND submitted_at >= now() - make_interval(days => :days)
  AND ST_DWithin(location::geography, :p::geography, :radius_m)
ORDER BY dist_m LIMIT 20;

-- Mapa público por bbox (ADR-0010)
SELECT ... FROM reports.reports
WHERE public_location && ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326)
  AND status IN ('RECEIVED','UNDER_REVIEW','NEEDS_INFO');
```

Todas las consultas van parametrizadas. Nunca se construye SQL concatenando cadenas.

## 6. Importación territorial

1. Una herramienta CLI (contenedor con GDAL) descarga la capa de la fuente registrada (p. ej., servicio ArcGIS de la Alcaldía en GeoJSON, paginando), **reproyecta EPSG:9377 → EPSG:4326**, valida (`ST_MakeValid` si hace falta, registrando cada corrección) y carga en una tabla de staging.
2. Un caso de uso `ImportTerritories` compara staging con los territorios vigentes. Inserta versiones nuevas (`valid_from = now()`), cierra las anteriores (`valid_to`) y emite `TerritoriesImported`.
3. Se activa la cobertura: `reporting_enabled = true` para Tejelo (o según Q-4).
4. **Primera tarea de verificación:** confirmar que la versión de PostGIS/PROJ elegida incluye EPSG:9377. Si no, reproyectar con ogr2ogr antes de la carga.

## 7. Estrategia de migraciones (Alembic)

- **Un solo historial lineal** para todo el monolito, con mensajes prefijados por módulo (`reports: add priority`). Así se evitan conflictos entre ramas de varios historiales.
- **Primera migración:** extensiones (`postgis`, `citext`), schemas y roles (`ecovision_migrator` con DDL, `ecovision_app` con DML y sin UPDATE/DELETE en `audit`, `ecovision_readonly` para analytics).
- **Datos de referencia** (categorías, roles) en migraciones idempotentes. **Datos territoriales y de negocio, nunca en migraciones**: van en herramientas de importación o en los propios casos de uso.
- **Autogenerate solo como borrador.** Toda migración se revisa a mano. GeoAlchemy2 crea índices GIST automáticamente, así que hay que revisar que no queden duplicados.
- **Patrón expand/contract** para los cambios que rompen compatibilidad: añadir columna nullable → rellenar → activar NOT NULL → retirar lo antiguo en una versión posterior.
- **CI:** `alembic upgrade head` sobre una base vacía, más una prueba de que los modelos y la base no divergen (autogenerate sin diferencias).
- **Producción:** las migraciones se ejecutan como un paso explícito del despliegue con el rol migrator. Copia de seguridad previa obligatoria.

## 8. Retención y volumen (estimaciones a validar)

- Piloto: del orden de cientos o pocos miles de reportes. Una sola instancia sobra.
- Particionado (`reports`, `audit_log`, `outbox`) cuando una tabla supere decenas de millones de filas o la purga lo requiera.
- Purgas programadas: `outbox` procesado (> 30 días **[H]**), `rate_limit_buckets`, `idempotency_keys` vencidas, `ip_hash` con más de N días **[H]**.
