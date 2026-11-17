# Modelo de dominio — EcoVision Medellín

**Fase:** 1 · **Estado:** revisión 2 (Q-1, Q-2 y Q-3 incorporadas) · **Fecha:** 2026-11-17
Nombres de código en inglés; explicación en español. **[H]** = parámetro configurable a calibrar en el piloto.

---

## 1. Lenguaje ubicuo

| Término (es) | Código | Definición |
|---|---|---|
| Reporte | `Report` | Lo que envía un ciudadano: foto(s), ubicación, categoría y descripción opcional. Es **evidencia**, no un hecho confirmado. |
| Punto crítico | `CriticalPoint` | Lugar confirmado por un moderador donde existe o existió una acumulación de residuos. Agrupa uno o más reportes aceptados. |
| Validación | `Validation` | Aporte individual de un ciudadano sobre un reporte o punto: "sigue ahí", "parece limpio" o foto reciente. |
| Intervención | `Intervention` | Acción de limpieza o recuperación sobre un punto crítico. |
| Verificación de limpieza | `CleanupVerification` | Decisión humana que aprueba o rechaza que un punto quedó limpio. |
| Reincidencia | `recurrence_count` | Número de veces que un punto solucionado volvió a confirmarse. |
| Territorio | `Territory` | Unidad político-administrativa: área metropolitana, municipio, comuna o corregimiento, barrio o vereda. |
| Cobertura | `reporting_enabled` | Indica si un territorio acepta reportes. |
| Análisis de imagen | `ImageAnalysis` | Resultado de la IA para una imagen. Siempre es una **sugerencia**. |
| Código público | `PublicCode` | Identificador legible para consultar un reporte sin cuenta. |

## 2. Agregados por módulo

### 2.1 community_reports — Agregado `Report` (raíz)

| Elemento | Tipo | Descripción |
|---|---|---|
| `id` | `ReportId` (UUIDv7) | Identidad interna |
| `public_code` | VO `PublicCode` | 8 caracteres Crockford Base32 aleatorios con prefijo, p. ej. `EV-7K3M9Q2A`. No secuencial y sin caracteres ambiguos (fácil de dictar). |
| `category` | VO `CategoryCode` | Referencia al catálogo `WasteCategory` |
| `location` | VO `GeoPoint(lat, lon)` + `LocationSource` (GPS, MANUAL, GPS_ADJUSTED) + `accuracy_m` | Ubicación exacta (privada) |
| `public_location` | VO `GeoPoint` | Ubicación aproximada pública |
| `territory_id` | `TerritoryId` | Barrio vigente al enviar el reporte |
| `description` | VO `ReportDescription` (≤ 500 caracteres **[H]**, sin HTML) | Opcional |
| `photos` | lista de `ReportPhoto(media_id, role, added_by)` | Entre 1 y N **[H: 3]** |
| `status` | enum `ReportStatus` | Ver §3.1 |
| `critical_point_id` | opcional | Se asigna al aceptar el reporte |
| `duplicate_of` | opcional `ReportId` | Se asigna al marcarlo como duplicado |
| `info_request` | opcional VO `InfoRequest(message, requested_at)` | Petición de información del moderador |
| `reporter_token_hash` | bytes | Prueba de autoría anónima |
| `submitted_at`, `version` | | Concurrencia optimista |
| `ai_training_consent` | VO `Consent(granted: bool, at, revoked_at?)` | DP-7 / RN-33. Por defecto `granted = false` |
| `special_subtype` | opcional enum | Solo para `SPECIAL_HAZARDOUS`. Opcional para el ciudadano; si lo omite, se guarda `UNKNOWN` (DP-2). Para otras categorías debe ser nulo. |

Entidad fuera del agregado: **`WasteCategory`** (catálogo: `code`, `name_es`, `help_es`, `icon`, `handling` (STANDARD \| SPECIAL), `safety_warning_es?`, `moderation_priority`, `active`, `sort_order`).

#### 2.1.1 Categorías definitivas y reglas de clasificación (decisión Q-2)

| # | Código | Nombre visible | Incluye | No incluye (va a…) |
|---|---|---|---|---|
| 1 | `ACCUMULATED_WASTE` | Basura acumulada | Bolsas y residuos domésticos u ordinarios amontonados; basura regada; residuos de barrido o poda pequeños mezclados con basura | Escombros (→2), muebles o enseres (→3), electrónicos, químicos o jeringas (→4) |
| 2 | `CONSTRUCTION_DEBRIS` | Escombros y residuos de construcción | Restos de obra o demolición: ladrillo, concreto, arena, baldosa, tierra de excavación, madera de obra | Tejas o láminas con asbesto, tarros de pintura o solventes (→4) |
| 3 | `BULKY_WASTE` | Muebles y residuos voluminosos | Muebles, colchones, sofás, puertas, poda o troncos grandes y objetos grandes que no caben en una bolsa | Neveras, lavadoras, televisores y otros aparatos eléctricos o electrónicos (→4); llantas (→4) |
| 4 | `SPECIAL_HAZARDOUS` | Residuos peligrosos o especiales *(DP-1)*. Ayuda: "Electrónicos, pilas, llantas, químicos, aceites, medicamentos, jeringas". Subtipo opcional (DP-2): electrónicos, pilas y baterías, llantas, químicos y aceites, medicamentos y riesgo biológico, asbesto, "No estoy seguro" (por defecto) | Aparatos eléctricos y electrónicos, pilas y baterías, bombillos, llantas, aceites usados, envases de químicos, pinturas o plaguicidas, medicamentos, jeringas y residuos con riesgo biológico, asbesto | — |
| 5 | `OTHER_WASTE` | Otros residuos | Lo que no encaje en 1-4 | Animales muertos (no son residuos en EcoVision: ver RN-32) |

**Regla de precedencia (evita solapamientos):** si en el lugar hay residuos de varias categorías, se elige la de **mayor precedencia**: `SPECIAL_HAZARDOUS` > `CONSTRUCTION_DEBRIS` > `BULKY_WASTE` > `ACCUMULATED_WASTE` > `OTHER_WASTE`. La razón es que el manejo especial y los riesgos dominan sobre el volumen. La interfaz no exige que el ciudadano conozca esta regla: cada opción muestra ejemplos con iconos, y el moderador puede corregir la categoría con motivo (RN-30).

**Nota normativa:** en la regulación del servicio de aseo (Decreto 1077 de 2015, art. 2.3.2.1.1, num. 42, según conceptos de la Superservicios), un "residuo sólido especial" es aquel que, por su naturaleza, composición, tamaño o volumen, no puede manejarse como un residuo ordinario. Ese término jurídico abarca también los voluminosos. En EcoVision, la categoría 4 se refiere a residuos **peligrosos o de manejo diferenciado**. Por eso su nombre visible es "Residuos peligrosos o especiales" (DP-1). Los RCD se rigen por la Resolución 0472 de 2017, modificada por la 1257 de 2021. EcoVision solo usa estas normas para orientar la clasificación; **no** determina obligaciones de gestión.

### 2.2 monitoring — Agregado `CriticalPoint` (raíz)

| Elemento | Tipo |
|---|---|
| `id`, `public_code` | UUIDv7, `PublicCode` |
| `location`, `public_location`, `territory_id` | igual que en `Report` (la ubicación inicial se toma del primer reporte aceptado y el moderador puede ajustarla) |
| `status` | enum `CriticalPointStatus` (§3.2) |
| `recurrence_count` | int ≥ 0 |
| `opened_at`, `resolved_at`, `last_status_change_at` | |
| `status_history` | entidades `StatusChange(from, to, actor, reason, at)`, append-only |
| `cleanup_verifications` | entidades `CleanupVerification(decision, intervention_id?, verified_by, notes, at)` |

### 2.3 community_validation — Agregado `Validation` (raíz, inmutable)

`id`, `target` (VO `ValidationTarget(type: REPORT|CRITICAL_POINT, id)`), `kind` (STILL_PRESENT, APPEARS_CLEAN, PHOTO_ONLY), `media_id?`, `device_hash`, `user_id?`, `created_at`.
Una vez creada no se modifica. Solo puede marcarse como `flagged` por abuso, lo que la excluye de los resúmenes.

### 2.4 interventions — Agregado `Intervention` (raíz)

`id`, `critical_point_id`, `responsible` (VO `Responsible(organization_id? | name)`), `status` (§3.3), `planned_date?`, `started_at?`, `completed_at?`, `evidence` (lista `InterventionPhoto(media_id, phase: BEFORE|AFTER)`), `observations`, `version`.

### 2.5 detection — Agregado `ImageAnalysis` (raíz)

`id`, `media_id`, `status` (PENDING, RUNNING, COMPLETED, FAILED), `model` (VO `ModelInfo(name, version, dataset_version)`), `quality` (VO `ImageQuality(blur_score, brightness, width, height, acceptable)`), `detections` (VO `Detection(label, confidence ∈ [0,1], bbox normalizada)`), `summary` (VO `AnalysisSummary(waste_likelihood, suggested_category?)`), `attempts`, `error_code?`.
Fase posterior: `ImageComparison(before_media_id, after_media_id, same_scene_confidence, change_score)`.

### 2.6 geospatial — Agregado `Territory` (raíz)

`id`, `level` (METRO_AREA, MUNICIPALITY, COMMUNE, NEIGHBORHOOD), `subtype` (barrio, vereda, comuna, corregimiento…), `parent_id`, `official_code`, `name`, `geometry` (MultiPolygon), `source` (VO `DataSourceRef`), `validity` (VO `ValidityPeriod(from, to?)`), `reporting_enabled`.
Entidad: **`DataSource`** (`name`, `publisher`, `url`, `license`, `license_verified`, `retrieved_at`).
Servicio de dominio: **`PublicLocationPolicy`**, que calcula la ubicación aproximada.

### 2.7 identity — Agregados `StaffUser` y `Organization`

- `StaffUser`: `id`, `email` (VO `Email`), `password_hash`, `status` (ACTIVE, DISABLED), `role_assignments` (`RoleAssignment(role, territory_scope?, organization_id?)`), `mfa_enabled`.
- `Organization`: `id`, `name`, `type` (PUBLIC_ENTITY, NGO, COMMUNITY_GROUP, COMPANY), `status`.
- Servicio: **`AuthorizationPolicy.can(principal, action, resource_territory)`**. Un alcance territorial cubre a sus descendientes: un moderador de la comuna 5 gestiona Tejelo.

### 2.8 environmental (fase 6), notifications (fase 7), analytics

- `EnvironmentalLayer(source, kind, period, resolution_m, storage_ref)` y `TerritoryMetric(territory_id, metric_code, period, value, layer_id)`.
- `Notification(channel, recipient_ref, template, payload, status, attempts)`. Los canales están pendientes (Q-11).
- Analytics no tiene agregados: son **definiciones de indicadores** (`IndicatorDefinition(code, name, formula_doc, unit, normalization)`) y proyecciones de lectura.

### 2.9 Compartidos

- `MediaObject` (shared/media): `id`, `kind` (ORIGINAL_SANITIZED, PUBLIC_DERIVATIVE, THUMBNAIL), `mime`, `size`, `dimensions`, `sha256`, `phash`, `visibility` (PRIVATE, PUBLIC), `moderation` (PENDING, APPROVED, REJECTED), `retention_until`.
- `AuditEntry` (shared/audit): append-only.

## 3. Máquinas de estado

### 3.1 `ReportStatus`

```
            submit
   (none) ─────────► RECEIVED ──start_review──► UNDER_REVIEW
                        │                        │  │  │  │
                        │ (moderador puede       │  │  │  └─ request_info ─► NEEDS_INFO ─(foto añadida o
                        │  decidir directamente) │  │  │                        │          timeout [H])─► UNDER_REVIEW
                        ▼                        ▼  ▼  ▼
                     ACCEPTED ◄── accept ───────┘  │  └── mark_duplicate ──► DUPLICATE (terminal)
                     (terminal; el seguimiento     └── reject ─────────────► REJECTED  (terminal)
                      continúa en el CriticalPoint)
```

Transiciones permitidas: `RECEIVED→UNDER_REVIEW`, `RECEIVED|UNDER_REVIEW→{ACCEPTED, REJECTED, DUPLICATE}`, `UNDER_REVIEW→NEEDS_INFO`, `NEEDS_INFO→{UNDER_REVIEW, REJECTED}`. Cualquier otra transición lanza `InvalidStatusTransition`.

### 3.2 `CriticalPointStatus`

```
 open (por ReportAccepted)
   ─► CONFIRMED ──InterventionStarted──► IN_INTERVENTION ──InterventionCompleted──► CLEANUP_PENDING_VERIFICATION
        ▲   ▲                              │ InterventionCancelled                     │            │
        │   └──────────────────────────────┘ (vuelve a CONFIRMED)                      │ rejected   │ approved
        │                                                                              ▼            ▼
        └───────────────────────────────────────────────────────────────────────── CONFIRMED     RESOLVED
                                                                                                   │
        reopen (nuevo reporte aceptado vinculado; recurrence_count += 1) ◄─────────────────────────┘
```

### 3.3 `InterventionStatus`

`PLANNED → IN_PROGRESS → COMPLETED`; `PLANNED|IN_PROGRESS → CANCELLED`. También se puede registrar directamente como `COMPLETED` si se informa a posteriori, con las mismas exigencias de evidencia.

### 3.4 Proyección pública (los 7 estados del documento maestro)

| Estado maestro | Fuente | Color | Etiqueta pública |
|---|---|---|---|
| 1. Nuevo reporte | Report.RECEIVED | Amarillo | "Pendiente de verificación" |
| 2. En verificación | Report.UNDER_REVIEW / NEEDS_INFO | Amarillo | "Pendiente de verificación" (al consultar el código, el historial detalla "Recibido" y "En revisión", o muestra la petición de información) |
| 3. Punto crítico confirmado | CP.CONFIRMED | Rojo | "Problema confirmado" |
| 4. En intervención | CP.IN_INTERVENTION | Azul | "En limpieza" |
| 5. Pendiente de verificar limpieza | CP.CLEANUP_PENDING_VERIFICATION | Azul | "Limpieza por verificar" |
| 6. Solucionado | CP.RESOLVED | Verde | "Limpieza verificada" |
| 7. Rechazado / duplicado | Report.REJECTED / DUPLICATE | — (no se muestra en el mapa) | "No publicado" / "Unido a otro reporte (código X)" al consultar el código |

Un reporte `ACCEPTED` muestra el estado de su punto crítico. Cada estado se comunica con color + icono + texto (WCAG: no depender solo del color).

**Simplicidad ciudadana (condición de Q-1):** en el mapa, la lista y las fichas, el ciudadano ve **un elemento con un estado**. Los reportes aceptados no aparecen como marcadores separados: se integran en la ficha de su punto crítico ("3 vecinos reportaron este lugar"). Los términos "punto crítico", "reporte vinculado" y "reincidencia" no aparecen en la interfaz ciudadana; se usan "lugar", "reportes de vecinos" y "el problema volvió a aparecer".

## 4. Eventos de dominio

| Evento | Emisor | Datos principales | Consumidores |
|---|---|---|---|
| `ReportSubmitted` | reports | report_id, media_ids, territory_id, category | detection (outbox), analytics |
| `ReportReviewStarted` | reports | report_id, moderator_id | audit |
| `ReportInfoRequested` | reports | report_id, message | (notifications, si hay canal) |
| `ReportPhotoAdded` | reports | report_id, media_id, by | detection |
| `ReportAccepted` | reports | report_id, critical_point_id \| `new`, location | **monitoring (in-process)** |
| `ReportRejected` | reports | report_id, reason_code | audit, analytics |
| `ReportMarkedDuplicate` | reports | report_id, duplicate_of | audit |
| `ValidationSubmitted` | validation | target, kind, media_id? | analytics, detection (si tiene foto) |
| `MediaModerated` | media | media_id, decision | reports (publicar foto) |
| `ImageAnalysisCompleted` / `ImageAnalysisFailed` | detection | analysis_id, media_id, summary | reports (indicador para el moderador) |
| `CriticalPointOpened` | monitoring | cp_id, report_id, territory_id | analytics |
| `CriticalPointStatusChanged` | monitoring | cp_id, from, to, actor | analytics, notifications |
| `CriticalPointReopened` | monitoring | cp_id, recurrence_count | analytics |
| `InterventionStarted` / `InterventionCompleted` / `InterventionCancelled` | interventions | intervention_id, cp_id | **monitoring (in-process)** |
| `CleanupVerified` / `CleanupRejected` | monitoring | cp_id, verification_id | analytics, notifications |
| `TerritoriesImported` | geospatial | source_id, count, valid_from | audit |

Todos los eventos llevan `event_id` (UUIDv7), `occurred_at` y `schema_version`.

## 5. Reglas de negocio

**Reportes**
- **RN-01** Un reporte necesita categoría activa, al menos 1 foto válida y una ubicación dentro de un territorio con `reporting_enabled = true`. Fuera de cobertura se rechaza con un mensaje comprensible (pendiente de Q-4).
- **RN-02** La descripción es opcional, se guarda como texto plano y tiene una longitud máxima **[H: 500]**.
- **RN-03** Al crear el reporte se generan `public_code` (único) y `reporter_token`. El token se devuelve una sola vez y solo se guarda su hash.
- **RN-04** El `territory_id` se asigna en el servidor según la ubicación y nunca se acepta del cliente.
- **RN-05** Una misma `Idempotency-Key` devuelve el mismo resultado durante su ventana **[H: 24 h]**. No se crea un reporte nuevo.
- **RN-06** Solo `MODERATOR` (con alcance sobre el territorio) o `ADMIN` puede cambiar el estado de un reporte. Toda decisión requiere un `reason_code` en los rechazos y se audita.
- **RN-07** Para marcar un duplicado hay que indicar un reporte destino existente y no rechazado. No se permiten cadenas: si el destino es a su vez duplicado, se resuelve a su raíz.
- **RN-08** Quien reportó solo puede añadir fotos con un `reporter_token` válido y mientras el reporte no sea terminal, o cuando esté en `NEEDS_INFO`.
- **RN-09** Los candidatos a duplicado son reportes y puntos no terminales a ≤ **[H: 30 m]**, recibidos en los últimos **[H: 30 días]**. Se muestran al moderador. **Nunca se fusionan de forma automática.**

**Puntos críticos**
- **RN-10** Un punto crítico solo se crea cuando un moderador acepta un reporte. La IA y las validaciones no pueden crearlo.
- **RN-11** Aceptar un reporte cerca de un punto `RESOLVED` exige que el moderador elija entre **reabrir** (`recurrence_count += 1`, → CONFIRMED) o **crear** un punto nuevo. El sistema propone reabrir si la distancia es ≤ **[H: 30 m]**.
- **RN-12** `RESOLVED` solo se alcanza con una `CleanupVerification` APPROVED de un moderador o admin, con al menos una foto posterior a la intervención (AFTER) o una foto de validación con fecha posterior al inicio de la intervención.
- **RN-13** Las validaciones "parece limpio" **no** cambian el estado. Pueden marcar el punto como "con señales de limpieza" en el panel para priorizar la revisión.
- **RN-14** El historial de estados es append-only. No se edita ni se borra.

**Validaciones**
- **RN-15** Máximo una validación por dispositivo, objetivo y tipo en una ventana **[H: 24 h]**. Las validaciones que superen el límite se rechazan con 429 y un mensaje amable.
- **RN-16** Solo se puede validar un objetivo visible públicamente y no terminal.
- **RN-17** Una validación con foto pasa por la misma tubería de `media` (saneado y moderación antes de publicarse).

**Intervenciones**
- **RN-18** Solo se registran sobre un punto `CONFIRMED` (o `IN_INTERVENTION` si se añade otra en paralelo **[H]**).
- **RN-19** Para completar una intervención se necesita al menos una foto AFTER. La foto BEFORE es recomendable pero no obligatoria **[H]**.
- **RN-20** `ORG_OPERATOR` solo gestiona las intervenciones de su organización. `MODERATOR` y `ADMIN`, las de su territorio.

**IA**
- **RN-21** Un `ImageAnalysis` nunca dispara transiciones de estado. Su resultado se guarda con el modelo y la versión, y se presenta como "Sugerencia automática".
- **RN-22** Las detecciones por debajo del umbral **[H]** no se muestran. Si la calidad de la imagen es baja (`acceptable = false`), se indica en el panel.

**Territorio y privacidad**
- **RN-23** Los límites territoriales solo se importan desde fuentes registradas en `DataSource`. Una importación nueva cierra la versión anterior (`valid_to`) y no modifica las asignaciones históricas.
- **RN-24** Las respuestas públicas nunca incluyen la ubicación exacta, el `device_hash`, la IP, el `reporter_token` ni fotos sin aprobar.
- **RN-25** Toda foto almacenada se recodifica sin metadatos. El original sin sanear nunca se persiste.

**Categorías (decisión Q-2)**
- **RN-26** Las categorías son exactamente las 5 de §2.1.1. Se clasifican por la regla de precedencia. Desactivar una categoría no afecta a los reportes históricos.
- **RN-27** Al elegir `SPECIAL_HAZARDOUS`, la interfaz muestra **antes del paso de foto** una advertencia que debe confirmarse con un toque: "No toques ni muevas estos residuos. Toma la foto desde una distancia segura." Lo mismo aplica a las validaciones de puntos de esta categoría.
- **RN-28** En `SPECIAL_HAZARDOUS` se muestra además: "Si hay peligro inmediato (derrame, fuego, olor fuerte a químicos o gas), llama a la línea de emergencias 123. EcoVision no atiende emergencias." *(123 verificado el 2026-11-17 como Número Único de Seguridad y Emergencias de Medellín. Si EcoVision se expande a otros municipios, el número se configura por territorio.)*
- **RN-29** Los reportes `SPECIAL_HAZARDOUS` van primero en la cola de moderación (`moderation_priority` más alta). No es la regla general de prioridad, que sigue pendiente de Q-8.
- **RN-30** El moderador puede corregir la categoría con un `reason_code` auditado. La categoría original se conserva en el historial.

**Animales muertos (decisión DP-8)**
- **RN-32** Un animal muerto en vía pública **no se trata como residuo**: puede ser la mascota de un vecino. No pertenece a ninguna de las 5 categorías y **no genera un reporte**.
  - En el paso 1, un enlace secundario y discreto ("¿Encontraste un animal muerto?") abre una pantalla informativa con lenguaje respetuoso. No es un botón grande que compita con las categorías.
  - La pantalla distingue dos casos, con textos configurables por territorio:
    - **Si el animal está herido o atropellado y sigue vivo:** llamar a la **línea 123** (módulo ambiental de la Secretaría de Medio Ambiente de Medellín). Verificado el 2026-11-17.
    - **Si el animal murió:** avisar al canal de recolección del operador de aseo. **El canal está pendiente de confirmar** (fuentes secundarias citan la Línea Amiga Emvarias; tarea T-1.19). Hasta confirmarlo, la pantalla no mostrará ningún número sin verificar.
  - Sugiere con delicadeza revisar si el animal lleva collar o placa, por si se puede avisar a su familia.
  - EcoVision **no guarda foto, ubicación ni ningún registro** del caso, y nada aparece en el mapa. Si un ciudadano lo reporta igualmente en otra categoría, el moderador lo rechaza con el motivo `OUT_OF_SCOPE`, sin publicar la foto.

**Fotos ciudadanas (decisión DP-7)**
- **RN-33** Una foto aportada por un ciudadano se publica, tras moderarla, bajo **CC BY 4.0**, con atribución genérica "Comunidad EcoVision" (sin datos personales). Solo puede usarse para entrenar o evaluar la IA si existe un **consentimiento específico, opcional y revocable**, registrado con el reporte. Revocar el consentimiento excluye la foto de futuros datasets de entrenamiento.

**Publicación (decisión Q-3)**
- **RN-31** Un reporte en `RECEIVED`, `UNDER_REVIEW` o `NEEDS_INFO` se muestra en el mapa público como "Pendiente de verificación", con ubicación aproximada, categoría y **sin fotos**. **Nunca** se representa, se cuenta ni se etiqueta como punto crítico confirmado, ni en el mapa ni en los indicadores.

## 6. Invariantes de los agregados (para tests unitarios)

- `Report`: `status = ACCEPTED ⇒ critical_point_id ≠ null`; `status = DUPLICATE ⇒ duplicate_of ≠ null ∧ duplicate_of ≠ id`; `photos ≥ 1`.
- `CriticalPoint`: `status = RESOLVED ⇒ última verificación = APPROVED`; `recurrence_count` nunca disminuye.
- `Intervention`: `status = COMPLETED ⇒ ∃ foto AFTER ∧ completed_at ≥ started_at` (si existe).
- `Validation`: inmutable después de creada, salvo `flagged`.
