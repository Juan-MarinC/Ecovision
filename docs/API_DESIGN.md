# Diseño de API — EcoVision Medellín

**Fase:** 1 · **Estado:** propuesta para revisión · **Fecha:** 2026-11-17
El contrato definitivo será el OpenAPI generado por FastAPI. Este documento es la referencia de diseño.

---

## 1. Convenciones

- **Base:** `/api/v1` para el público y `/api/v1/admin` para el personal. El versionado va en la ruta.
- **Formato:** JSON (`application/json`) en UTF-8. Subidas en `multipart/form-data`.
- **Nombres:** recursos en plural y en inglés; campos en `snake_case`.
- **Coordenadas:** `lat` y `lon` en WGS84 (EPSG:4326). En GeoJSON el orden es `[lon, lat]`.
- **Fechas:** ISO 8601 con zona (`2026-11-17T15:04:05Z`).
- **Errores:** RFC 9457 `application/problem+json`:
  ```json
  { "type": "https://ecovision.example/problems/out-of-coverage",
    "title": "Ubicación fuera de la zona del piloto",
    "status": 422, "code": "OUT_OF_COVERAGE",
    "detail": "Por ahora recibimos reportes solo en el barrio Tejelo.",
    "errors": [{ "field": "lat", "code": "out_of_range" }],
    "request_id": "…" }
  ```
  `title` y `detail` en lenguaje cotidiano, porque se pueden mostrar directamente al ciudadano. `code` es estable para que el frontend lo procese.
- **Paginación:** por cursor (`?limit=50&cursor=…`). Respuesta: `{ "items": [...], "next_cursor": "…" | null }`. Límite máximo de 100.
- **Concurrencia:** los recursos mutables devuelven `ETag` (versión). Las transiciones exigen `If-Match`; si la versión no coincide, se responde **412**.
- **Idempotencia:** `Idempotency-Key: <uuid>` es obligatorio en `POST /reports` y en las validaciones. Recomendado en el resto de POST públicos.
- **Rastreo:** cada respuesta incluye `X-Request-Id`.
- **Seguridad:** CORS solo para los orígenes propios. La API del panel requiere cookie de sesión y la cabecera `X-CSRF-Token` en los métodos mutables.

### Códigos de estado usados

| Código | Uso |
|---|---|
| 200 / 201 / 204 | Éxito / creado (con `Location`) / sin contenido |
| 400 | Petición mal formada |
| 401 | Sin sesión o sesión vencida (panel) |
| 403 | Sin permiso, o el recurso está fuera del alcance territorial |
| 404 | No existe o no es visible para quien consulta (no se distingue, para evitar enumeración) |
| 409 | Conflicto de negocio: transición inválida o duplicado de idempotencia con otro cuerpo |
| 412 | `If-Match` no coincide |
| 413 | Archivo demasiado grande |
| 415 | Tipo de archivo no permitido |
| 422 | Validación de campos o regla de negocio (p. ej., fuera de cobertura) |
| 429 | Límite de frecuencia (con `Retry-After`) |
| 503 | Dependencia no disponible |

## 2. API pública (portal ciudadano, sin cuenta)

### 2.1 Catálogos y territorio

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/v1/categories` | Categorías activas, en orden de presentación: `[{code, name, help, icon, handling: "STANDARD"\|"SPECIAL", safety_warning?, emergency_notice?, subtypes?: [{code, name}]}]`. Los textos de advertencia vienen del servidor para poder corregirlos sin publicar una nueva versión del frontend (RN-27, RN-28). |
| GET | `/api/v1/coverage` | Territorios que aceptan reportes: `[{id, name, level, bbox}]` y la geometría simplificada en GeoJSON (para dibujar la zona del piloto) |
| GET | `/api/v1/territories/locate?lat=&lon=` | ✅ Implementado. `{neighborhood:{id,code,name}, commune:{…}, municipality:{…}, reporting_enabled}`. La cobertura se hereda: activar una comuna cubre sus barrios. Responde 404 `OUTSIDE_TERRITORY` fuera de todo territorio y 422 `VALIDATION_ERROR` con coordenadas inválidas. Se usa en el paso 3 para confirmar "Estás en Tejelo". Límite de frecuencia pendiente (T-2.12). |

### 2.2 Reportes

**`POST /api/v1/reports`** · `multipart/form-data` · Cabeceras: `Idempotency-Key` (obligatoria), `X-Challenge-Solution` (desafío antibots)

| Campo | Tipo | Validación |
|---|---|---|
| `category_code` | string | Existe y está activa (`ACCUMULATED_WASTE`, `CONSTRUCTION_DEBRIS`, `BULKY_WASTE`, `SPECIAL_HAZARDOUS`, `OTHER_WASTE`) |
| `special_subtype` | enum? | Solo si `category_code = SPECIAL_HAZARDOUS`; si no, 422. Valores: `ELECTRONIC`, `BATTERIES`, `TIRES`, `CHEMICALS_OILS`, `MEDICAL_BIOHAZARD`, `ASBESTOS`, `UNKNOWN`. Si se omite, se guarda `UNKNOWN` (DP-2). |
| `lat`, `lon` | number | −90..90 / −180..180, dentro de un territorio con cobertura |
| `location_source` | enum | `GPS` \| `MANUAL` \| `GPS_ADJUSTED` |
| `location_accuracy_m` | number? | 0..10000 |
| `description` | string? | ≤ 500 caracteres, se recorta, sin caracteres de control |
| `photo` | file | JPEG/PNG/WebP por bytes mágicos, ≤ **[H: 10 MB]**, ≤ **[H: 40 MP]** |
| `device_id` | string? | Identificador aleatorio generado por la PWA (no es una huella del navegador) |
| `ai_training_consent` | boolean? | Por defecto `false`. Casilla opcional, no premarcada (DP-7). Revocable con `X-Reporter-Token` mediante `DELETE /api/v1/reports/{public_code}/ai-training-consent` → 204. |

Respuesta **201**:
```json
{ "public_code": "EV-7K3M9Q2A",
  "reporter_token": "<secreto de un solo uso, 43 caracteres base64url>",
  "status": { "code": "PENDING_VERIFICATION", "label": "Pendiente de verificación", "color": "yellow" },
  "submitted_at": "…",
  "territory": { "neighborhood": "Tejelo", "commune": "Castilla" },
  "lookup_url": "/r/EV-7K3M9Q2A" }
```
Errores: 413, 415, 422 (`OUT_OF_COVERAGE`, `INVALID_IMAGE`, `CATEGORY_INACTIVE`), 429, 409 (misma `Idempotency-Key` con otro cuerpo).

**`GET /api/v1/reports/{public_code}`**: consulta pública (pantalla 6).
```json
{ "public_code": "EV-7K3M9Q2A",
  "category": { "code": "ACCUMULATED_WASTE", "name": "Basura acumulada" },
  "status": { "code": "CONFIRMED", "label": "Problema confirmado", "color": "red" },
  // códigos públicos posibles: PENDING_VERIFICATION | CONFIRMED | IN_CLEANUP | CLEANUP_TO_VERIFY | RESOLVED | NOT_PUBLISHED | MERGED
  "submitted_at": "…",
  "territory": { "neighborhood": "Tejelo", "commune": "Castilla" },
  "public_location": { "lat": 6.29, "lon": -75.57 },
  "photos": [{ "url": "https://…/public/…webp", "thumbnail_url": "…" }],
  "info_request": null,
  "critical_point_code": "PC-3J8D2W1M",
  "history": [{ "at": "…", "label": "Recibido" }, { "at": "…", "label": "Problema confirmado" }],
  "validation_summary": { "still_present": 3, "appears_clean": 0, "last_at": "…" } }
```
`photos` solo contiene fotos aprobadas, y solo si el reporte fue aceptado (RN-31). Si el reporte es `DUPLICATE`, `merged_into` devuelve el código público del **lugar** al que se unió (nunca el código de seguimiento de otra persona, que funciona como identificador de quien reportó). `info_request` solo se devuelve con la cabecera `X-Reporter-Token` de quien reportó: el código de un pendiente es visible en el mapa. Responde 404 si no existe. *(Ajuste de seguridad del 2026-11-18.)*

**`POST /api/v1/reports/{public_code}/photos`** · multipart · Cabecera `X-Reporter-Token`: quien reportó añade una foto (RN-08). Respuestas: 201 · 403 (token inválido) · 409 (estado terminal) · 413/415/429.

### 2.3 Mapa y lista

**`GET /api/v1/map/features?bbox=minLon,minLat,maxLon,maxLat&status=&category=`**
- Devuelve un GeoJSON `FeatureCollection` con un límite de **[H: 2000]** features. Si se supera, `truncated: true` para que el cliente pida acercar el mapa.
- Cada feature: `geometry` = `public_location` y `properties: { kind: "report"|"critical_point", code, status:{code,label,color}, category, recurrence: 0, updated_at }`.
- Incluye reportes no terminales sin aceptar (amarillo, "Pendiente de verificación", sin fotos, RN-31) y puntos críticos (rojo, azul, verde; los resueltos solo durante los últimos **[H: 90 días]**). Los reportes aceptados no se devuelven como features propias: se integran en la ficha de su punto (simplicidad ciudadana, Q-1).
- El `status.code` público es una proyección (DOMAIN_MODEL §3.4): `PENDING_VERIFICATION`, `CONFIRMED`, `IN_CLEANUP`, `CLEANUP_TO_VERIFY`, `RESOLVED`. Los estados internos no se exponen.
- Cabeceras de caché: `Cache-Control: public, max-age=30`.

**`GET /api/v1/map/items?territory_id=&status=&category=&near=lat,lon&limit=&cursor=`**: la **alternativa en lista** con la misma información esencial que el mapa (UX §4 Pantalla 3), más `neighborhood` y `distance_m` cuando se envía `near`.

**`GET /api/v1/critical-points/{code}`**: ficha pública del punto, con fotos aprobadas, estado, historial público, intervenciones (fecha, organización, fotos antes/después aprobadas), resumen de validaciones y `recurrence_count`.

### 2.4 Ayudar a mi comunidad

**`GET /api/v1/community/needs-verification?near=lat,lon&territory_id=&limit=`**: elementos visibles que necesitan validación (sin validaciones recientes, o puntos en `CLEANUP_PENDING_VERIFICATION`). La ubicación es opcional; si no se envía `near`, se ordena por antigüedad dentro del territorio. Nunca expone datos del autor.

**`POST /api/v1/reports/{code}/validations`** y **`POST /api/v1/critical-points/{code}/validations`** · multipart · `Idempotency-Key` + desafío antibots

**Implementado (2026-12-01):** `Idempotency-Key` aceptada pero opcional, para no romper una PWA vieja que siga en caché (sin ella rige RN-15). Un reintento con la misma clave devuelve el mismo aporte con 201; la misma clave con otros datos da 409 `IDEMPOTENCY_CONFLICT`. La PWA la envía y solo la reutiliza tras un corte de red. El desafío antibots sigue aplazado (DP-10).

| Campo | Tipo | Validación |
|---|---|---|
| `kind` | enum | `STILL_PRESENT` \| `APPEARS_CLEAN` \| `PHOTO_ONLY` |
| `photo` | file? | Obligatoria si `PHOTO_ONLY`. Mismas reglas que en reportes. |
| `device_id` | string | Obligatorio (RN-15) |

Respuestas: **201** `{ "id": "…", "message": "Gracias. Tu confirmación ayuda a revisar este lugar." }` · 404 · 409 (objetivo terminal o no validable) · 429 (`ALREADY_VALIDATED_RECENTLY`).

### 2.5 Resumen para la página de inicio

**`GET /api/v1/summary?territory_id=`**: `{ indicators: [{code, label, value, definition}], as_of }` con `ACTIVE_CRITICAL_POINTS`, `RECOVERED_PLACES` (limpieza verificada en 30 días) y `REPORTS_LAST_7_DAYS`. Son cifras sencillas, sin gráficos (UX §4 Pantalla 1), y cada una lleva su `definition`. Mismo formato que el dashboard del panel.

## 3. API administrativa (`/api/v1/admin`)

Todas requieren sesión. Entre corchetes, el permiso necesario. El alcance territorial se aplica a cada recurso.

### 3.1 Autenticación

| Método | Ruta | Cuerpo / Respuesta |
|---|---|---|
| POST | `/auth/login` | ✅ `{email, password}` → **200** `{csrf_token, user}` + cookie `ev_session` (`HttpOnly; SameSite=Strict; Path=/api/v1/admin`; `Secure` fuera de desarrollo local). Un 204 no puede llevar el token CSRF en el cuerpo, por eso es 200. 401 genérico `INVALID_CREDENTIALS` (no revela si el email existe ni si la cuenta está bloqueada). `{email, password, totp_code?}`: si la cuenta tiene TOTP, sin código responde 401 `MFA_REQUIRED` (sin contar como fallo) y con un código erróneo o repetido 401 `MFA_INVALID` (cuenta para el bloqueo). Un ADMIN sin TOTP solo puede usar `/auth/me`, `/auth/logout` y `/auth/mfa/*`; el resto responde 403 `MFA_ENROLLMENT_REQUIRED`. |
| POST | `/auth/mfa/setup` | Genera un secreto pendiente → `{manual_key, otpauth_uri}` (`Cache-Control: no-store`). 422 si ya está activo. |
| POST | `/auth/mfa/confirm` | `{code}` → 204 y activa el TOTP; 422 si el código no coincide. |
| POST | `/auth/logout` | ✅ 204. Exige la cabecera `X-CSRF-Token` (si falta, 403 `CSRF_FAILED`) y revoca la sesión en el servidor. |
| GET | `/auth/me` | ✅ `{id, email, roles:[{role, territory_id, organization_id}]}`. 401 `NOT_AUTHENTICATED` sin sesión válida. |
| POST | `/auth/password` | ✅ Cambio de la propia contraseña: `{current_password, new_password}` → 204. Mínimo 12 caracteres, sin el usuario del correo y fuera de la lista de comunes (`WEAK_PASSWORD`). Una actual errónea → 422 `INVALID_CURRENT_PASSWORD` y cuenta para el bloqueo (5 → bloqueo y cierre de sesiones). Cierra las demás sesiones. Con una contraseña temporal, la sesión solo puede usar `/auth/me`, `/auth/logout`, `/auth/password` y `/auth/mfa/*`; el resto responde 403 `PASSWORD_CHANGE_REQUIRED`. |

### 3.2 Reportes y moderación

| Método | Ruta | Permiso | Notas |
|---|---|---|---|
| GET | `/reports?status=&territory_id=&category=&from=&to=&priority=&q=&cursor=` | report:read | Filas: código, fecha, barrio, categoría, estado, prioridad, nº de fotos, nº de validaciones, indicador de IA, posible duplicado |
| GET | `/reports/{id}` | report:read | Detalle completo: ubicación exacta, fotos (URL prefirmada de TTL corto), historial, validaciones, análisis IA, candidatos a duplicado |
| GET | `/reports/{id}/duplicate-candidates` | report:read | `[{kind, id, code, distance_m, status, submitted_at, thumbnail_url}]` |
| POST | `/reports/{id}/review` | report:moderate | RECEIVED → UNDER_REVIEW. Requiere `If-Match`. |
| POST | `/reports/{id}/decisions` | report:moderate | Ver abajo. Requiere `If-Match`. |
| PATCH | `/reports/{id}` | report:moderate | Solo `priority`, `category_code` (corrección) y ajuste de `location`, con motivo. Queda auditado. |

**`POST /reports/{id}/decisions`**:
```json
{ "decision": "ACCEPT",            // ACCEPT | REJECT | MARK_DUPLICATE | REQUEST_INFO
  "critical_point": { "mode": "NEW" },          // ACCEPT: NEW | LINK {id} | REOPEN {id}
  "duplicate_of": null,                          // MARK_DUPLICATE: report id
  "reason_code": null,                           // REJECT: NOT_WASTE | OUT_OF_SCOPE | INAPPROPRIATE | INSUFFICIENT_EVIDENCE | SPAM
  "message": null,                               // REQUEST_INFO: texto visible al consultar el código
  "approve_media_ids": ["…"] }                   // opcional: aprobar fotos en el mismo acto
```
Respuestas: 200 con el reporte actualizado · 409 `INVALID_TRANSITION` · 412 · 422 (falta un campo condicional, o `REOPEN` sobre un punto que no está `RESOLVED`).

### 3.3 Fotos

| Método | Ruta | Permiso | Notas |
|---|---|---|---|
| GET | `/media/pending?cursor=` | media:moderate | Cola de fotos pendientes |
| POST | `/media/{id}/moderation` | media:moderate | `{decision: APPROVE \| REJECT, reason?, blur_regions?: [{x, y, w, h}]}` (fracciones 0-1, máximo 20). Aprobar genera la derivada pública con esas zonas borradas de forma irreversible. Aprobar otra vez una foto ya aprobada, con zonas, reemplaza su derivada, que conserva las zonas anteriores y suma las nuevas (nunca destapa lo ya borrado; el máximo cuenta la suma). Zonas fuera de la foto o al rechazar → 422 `INVALID_BLUR_REGION` (ADR-0011). |

### 3.4 Puntos críticos

| Método | Ruta | Permiso | Notas |
|---|---|---|---|
| GET | `/critical-points?status=&territory_id=&recurrent=true&cursor=` | cp:read | |
| GET | `/critical-points/{id}` | cp:read | Línea de tiempo completa: reportes, validaciones, intervenciones y verificaciones |
| PATCH | `/critical-points/{id}` | cp:manage | Ajuste de ubicación con motivo |
| POST | `/critical-points/{id}/cleanup-verification` | cp:verify | `{decision: APPROVED \| REJECTED, evidence_media_ids:[…], intervention_id?, notes}`. Exige `If-Match`. 422 si no cumple RN-12. |

### 3.5 Intervenciones

| Método | Ruta | Permiso | Notas |
|---|---|---|---|
| GET | `/interventions?critical_point_id=&organization_id=&status=` | intervention:read | |
| POST | `/interventions` | intervention:manage | `{critical_point_id, organization_id? \| responsible_name?, planned_date?, observations?}` → 201 PLANNED |
| POST | `/interventions/{id}/start` | intervention:manage | `{started_at?}` |
| POST | `/interventions/{id}/media` | intervention:manage | multipart `{photo, phase: BEFORE \| AFTER}` |
| POST | `/interventions/{id}/complete` | intervention:manage | `{completed_at?, observations?}`. 422 si no hay foto AFTER (RN-19). |
| POST | `/interventions/{id}/cancel` | intervention:manage | `{reason}` |

### 3.6 Personal, organizaciones y territorio

| Método | Ruta | Permiso |
|---|---|---|
| ✅ GET/POST | `/users` (POST `{email, display_name?, role, territory_id?, organization_id?}` → 201 `{id, temporary_password}`, `Cache-Control: no-store`), PATCH `/users/{id}` (`{status: ACTIVE \| DISABLED}`; desactivar cierra sus sesiones), POST `/users/{id}/roles`, DELETE `/users/{id}/roles/{assignment_id}`, POST `/users/{id}/password-reset` (→ otra temporal y cierre de sesiones). Nadie se desactiva, se quita el rol ADMIN ni restablece su propia contraseña, y siempre queda un ADMIN activo (409 `STAFF_CHANGE_NOT_ALLOWED`) | user:manage (ADMIN) |
| ✅ GET | `/territories` (comunas y barrios vigentes, para elegir el alcance de un rol) | user:manage (ADMIN) |
| GET/POST/PATCH | `/organizations` | org:manage |
| GET | `/territories?level=&parent_id=` · PATCH `/territories/{id}` (`reporting_enabled`) | territory:manage |
| GET | `/data-sources` | territory:read |
| GET | `/audit?resource_type=&resource_id=&actor_id=&from=&to=` | audit:read |

La importación de territorios se hace por **CLI**, no por API (ver `DATABASE_DESIGN.md` §6).

### 3.7 Analítica (MVP básico; ampliación en fase 7)

| Método | Ruta | Respuesta |
|---|---|---|
| GET | `/analytics/dashboard?territory_id=` | `{indicators:[{code, label, value, definition, as_of}], recent_reports:[…]}`: recibidos, puntos activos, pendientes de verificación, intervenciones en curso, recuperados (UX §5 Pantalla 1) |
| GET | `/analytics/timeseries?indicator=&territory_id=&granularity=week&from=&to=` | Fase 7 |
| GET | `/analytics/by-territory?indicator=&level=COMMUNE&normalize=population` | Fase 7 (requiere fuente de población) |

## 4. API interna del motor de IA (no pública)

**`POST /v1/analyses`** (red interna, `Authorization: Bearer <service-token>`)
```json
// petición
{ "analysis_id": "uuid", "image_url": "https://storage/…?X-Amz-Signature=…", "tasks": ["quality", "detect"] }
// respuesta 200
{ "analysis_id": "uuid",
  "model": { "name": "…", "version": "…", "dataset_version": "…" },
  "quality": { "blur_score": 123.4, "brightness": 0.52, "width": 1600, "height": 1200, "acceptable": true },
  "detections": [{ "label": "garbage_bag", "confidence": 0.87, "bbox": [0.12, 0.40, 0.30, 0.25] }],
  "summary": { "waste_likelihood": 0.91, "suggested_category": "ACCUMULATED_WASTE" },
  "timings_ms": { "fetch": 80, "inference": 420 } }
```
Errores: 400 (URL inválida), 422 (imagen ilegible), 503 (modelo no cargado). `GET /v1/model` devuelve la información del modelo cargado. `GET /health` comprueba que el servicio responde.

**Implementado (2026-12-02, paso 1 de F5a), en `ai-engine/`:**
- **Qué responde:** de momento solo calidad de la foto, con el modelo `calidad-pillow 1`, `detections: []` y `summary: null`. El detector (ADR-0007) llenará esos dos campos sin cambiar el contrato.
- **Campos que cambian respecto al diseño:** `quality.issues` (`BLURRY`, `DARK`, `OVEREXPOSED`, `SMALL`) y `timings_ms` (`fetch`, `analysis`) son nuevos; `tasks` no se usa.
- **Errores:**
  - 401: token de servicio inválido;
  - 400: la URL no es del almacenamiento configurado (`AI_ALLOWED_IMAGE_ORIGIN`; sin redirecciones);
  - 422: imagen ilegible o de más de 12 MB o 40 MP. El backend la registra como `FAILED` y no reintenta;
  - 502: no se pudo leer del almacenamiento. El outbox reintenta con una URL nueva.
- **Pendiente:** `GET /v1/model` y el 503 llegan con el detector.
- **En el panel:** el worker guarda cada resultado en `detection.image_analyses`, y el moderador lo ve como «Sugerencia automática» en `photos[].analysis` de `GET /admin/reports/{id}`. Ninguna respuesta pública lo incluye.

## 5. Límites de frecuencia iniciales [H]

| Endpoint | Límite por IP hasheada | Por dispositivo |
|---|---|---|
| POST /reports | 10 / hora | 5 / hora |
| POST validations | 30 / hora | 1 por objetivo y tipo cada 24 h |
| GET /territories/locate | 60 / min | — |
| GET /map/* | 120 / min | — |
| POST /admin/auth/login | 10 / 15 min por IP + bloqueo progresivo por cuenta | — |

Los valores son iniciales, configurables y se revisarán con el tráfico real del piloto.

**Implementado:** todos los de la tabla, con ventana fija en PostgreSQL, respuesta 429 `RATE_LIMITED` y cabecera `Retry-After`. Además, 20 fotos añadidas por IP y hora. El límite de `GET /map/*` (2026-12-01) cubre todas las lecturas públicas con un solo contador: mapa, lista, «Ayudar a mi comunidad», fichas de lugar, consulta por código y categorías. Los envíos no cuentan para él. Con CGNAT móvil varios vecinos pueden compartir IP: es lo primero que hay que revisar con el tráfico del piloto.
