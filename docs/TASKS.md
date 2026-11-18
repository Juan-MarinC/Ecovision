# Tareas — EcoVision Medellín

**Actualizado:** 2026-11-17 (revisión 2)
Estados: `Hecha` · `En curso` · `Pendiente` · `Bloqueada (motivo)`. Las tareas se ejecutan en orden dentro de cada fase, salvo que se indique que pueden ir en paralelo (∥). Las puertas G1-G4 están definidas en ROADMAP.

> ✅ **Puerta G3 superada (2026-11-17):** responsable legal definido (DP-5) y presupuesto aplazado (DP-6). F2 puede empezar **en local** (coste cero, datos sintéticos) cuando el responsable dé la orden. ⛔ Siguen bloqueados el despliegue remoto (G3b) y cualquier dato real (G4).

## F1 — Arquitectura y planificación

| ID | Tarea | Depende | Estado |
|---|---|---|---|
| T-1.1 | Analizar los documentos maestro y UX/UI: contradicciones, vacíos y preguntas | — | Hecha |
| T-1.2 | Investigar fuentes territoriales (Alcaldía, GeoMedellín, MEData, DANE) | — | Hecha (parcial: faltan licencias, T-1.9) |
| T-1.3 | Investigar satélite (Sentinel-2, Landsat, GEE) | — | Hecha (aviso legal de Copernicus revisado: libre, completo y abierto, con atribución. Releer el PDF completo en F6) |
| T-1.4 | Investigar datasets y licencias de detectores (código y pesos) | — | Hecha (RF-DETR, D-FINE, RT-DETR, YOLOX y torchvision verificados en GitHub. RT-DETR y YOLOX no declaran licencia separada para sus pesos) |
| T-1.5 | Redactar los documentos de la fase 1 y los ADRs | T-1.1..4 | Hecha (rev. 2) |
| T-1.6 | Elegir el mapa base: términos, coste y rendimiento de 2-3 opciones (EXTERNAL_SOURCES §5) | — | Hecha: ADR-0014 (Protomaps/PMTiles) aceptado (DP-9) |
| T-1.7 | Responder las preguntas P0 | — | Hecha: Q-1, Q-2 y Q-3. Parcial: Q-5. **Q-6 pendiente.** |
| T-1.8 | Incorporar las respuestas en los documentos y ADRs | T-1.7 | Hecha (rev. 2) |
| T-1.9 | Confirmar con la Alcaldía la licencia y vigencia de la capa de barrios (Q-10) | — | Pendiente ∥ |
| T-1.10 | Decidir el nombre visible y el subtipo de residuos especiales, y el caso de animales muertos (DP-1, DP-2, DP-8) | — | Hecha (DP-8: solo orientar, sin registro) |
| T-1.11 | Aprobar la licencia del proyecto (DP-3, ADR-0012) | — | Hecha: Apache-2.0 + CC BY 4.0 |
| T-1.12 | Aprobar el detector candidato para F5a (DP-4, ADR-0007) | — | Hecha: RF-DETR + D-FINE (pesos solo COCO) |
| T-1.13 | Definir formalmente el responsable del tratamiento de datos (DP-5) | — | Hecha: persona natural promotora |
| T-1.14 | Aprobar el presupuesto y las etapas de despliegue (DP-6, ADR-0013). Verificar precios vigentes el día de la decisión. | F2 en local | ⏸ Aplazada hasta tener el proyecto en local |
| T-1.15 | Redactar política de tratamiento, aviso de privacidad y términos de uso, incluidas la licencia CC BY 4.0 de las fotos y el consentimiento opcional para la IA (DP-7), para revisión legal | T-1.13, T-1.20 | Pendiente ∥ (necesaria antes de G4, no antes de F2) |
| T-1.20 | Definir el correo exclusivo del proyecto y la dirección de notificaciones del responsable para la política (PRIVACY_COMPLIANCE §2) | — | Pendiente (acción del responsable) |
| T-1.16 | Verificar el número de emergencias que se mostrará en la categoría especial (RN-28) | — | Hecha: 123 verificado en fuentes oficiales de la Alcaldía |
| T-1.17 | Aceptación formal de los ADRs técnicos → puerta G1 | T-1.10 | Hecha (G1 superada) |
| T-1.18 | Verificar qué canal oficial atiende animales muertos en vía pública en Medellín y redactar el texto respetuoso de la pantalla informativa (RN-32) | — | Parcial: animales heridos → 123 (verificado). Animales muertos → canal sin confirmar en fuentes oficiales. El texto se redacta al cerrar T-1.19. |
| T-1.19 | Confirmar directamente con Emvarias (teléfono o PQRS) el canal de recolección de animales muertos en vía pública. Las fuentes secundarias citan 604 444 56 36. | — | Pendiente ∥ (requiere contacto humano) |

## F2 — Infraestructura y backend base (etapa 0: local, datos sintéticos)

**F2 iniciada el 2026-11-17** por orden del responsable.

| ID | Tarea | Depende | Estado |
|---|---|---|---|
| T-2.1 | Inicializar el repositorio git, `LICENSE` (Apache-2.0), `NOTICE`, `docs/LICENSE` (CC BY 4.0), CONTRIBUTING con DCO, `.gitignore` (excluye `.env` y `.claude/`), `.editorconfig`, README | — | Hecha (sin commits: se hacen cuando el responsable lo pida) |
| T-2.2 | Spike: proveedor S3-compatible → actualizar ADR-0006 | T-2.1 | Hecha: SeaweedFS 4.54 (Apache-2.0) |
| T-2.3 | Docker Compose: PostGIS, S3, API, worker; verificar EPSG:9377 | T-2.1, T-2.2 | Hecha: `docker compose up -d --build` levanta db, storage, `migrate` (migraciones y buckets, termina con 0), api (58000) y worker, con healthchecks y `restart: unless-stopped`. Imagen única `backend/Dockerfile` (Python 3.14-slim, usuario sin privilegios). Verificado desde cero en un proyecto desechable: `/ready` 200 con BD y S3. EPSG:9377 ausente → `outSR=4326` (ADR-0005). El proxy se añade con el frontend (F3). |
| T-2.4 | Esqueleto backend: kernel, configuración, `/health` y `/ready`, logs JSON | T-2.1 | Hecha: kernel (UUIDv7, Clock, errores), configuración, `/health`, `/ready` (BD + S3), middleware `X-Request-Id` (acepta el del cliente solo si es inocuo), logs JSON con request_id y request_id propagado a la auditoría (test). **UoW y EventBus in-process pasan a F3:** hoy la transacción la abre el composition root (`engine.begin()`); el bus se crea con el primer evento entre módulos (`ReportAccepted` → monitoring), para no añadir código sin uso. |
| T-2.5 | import-linter con las reglas de dependencia | T-2.4 | Hecha: 6 contratos (kernel y componentes compartidos sin frameworks, capas de geospatial e identity, independencia entre módulos). Cada módulo nuevo añade los suyos. |
| T-2.6 | Alembic: extensiones, roles, schemas base | T-2.3, T-2.4 | Hecha: migraciones 0001-0005 (outbox, auditoría append-only, geo, identity, rate limits, media) y roles de mínimo privilegio verificados con tests. Idempotencia y catálogo de categorías → F3 (con reports). |
| T-2.7 | `shared/media`: validación, recodificación sin EXIF, hashes, adaptador S3 + tests | T-2.4, T-2.2 | Hecha: migración 0005 (`media.media_objects`), saneado con Pillow (firma de archivo, 10 MB, 40 MP, decodificación completa, orientación aplicada, JPEG sin metadatos, máximo 4096 px **[H]**), sha256 y dHash de 64 bits, adaptador S3 (boto3) y `StoreUploadedImage` (primero el objeto, luego el registro PRIVATE/PENDING). CLI `init-storage`. Verificado contra SeaweedFS: sin EXIF/GPS, URL prefirmada funcional y lectura anónima rechazada (403). |
| T-2.8 | Módulo geospatial: Territory, `locate`, `PublicLocationPolicy` + tests | T-2.6 | Hecha: migración 0002, dominio (`GeoPoint`, `TerritoryPath` con cobertura heredada, `snap_to_grid`), casos de uso (localizar, importar con versionado, activar cobertura), repositorio PostGIS, `GET /api/v1/territories/locate` con errores RFC 9457 y contratos de capas en import-linter. |
| T-2.9 | Importación territorial desde el servicio ArcGIS oficial con `outSR=4326`, sin GDAL | T-2.8 | Hecha: CLI `import-medellin-territories`, 1 municipio, 23 comunas y corregimientos, 332 barrios y veredas. Idempotente. Tejelo (0504) → Castilla (05) → Medellín verificado por API con un punto calculado dentro del polígono oficial. La licencia sigue sin confirmar (T-1.9): solo uso local. |
| T-2.10 | Módulo identity: usuarios, Argon2id, sesiones, CSRF, RBAC territorial, CLI del primer admin + tests | T-2.6 | Hecha: migración 0003 (usuarios, roles, organizaciones, asignaciones con alcance territorial y sesiones). Dominio: `Principal.can` con alcance heredado, bloqueo tras 5 fallos y sesión de 8 h con 30 min de inactividad **[H]**. Login con verificación ficticia para usuarios inexistentes (no filtra por tiempo), cookie `HttpOnly; SameSite=Strict` y CSRF en mutaciones. Auditoría de USER_CREATED, LOGIN_SUCCEEDED, LOGIN_FAILED y LOGOUT. CLI `create-admin`. Pendiente para F4: TOTP de ADMIN, gestión de usuarios y roles por API, cambio de contraseña y lista de contraseñas comunes. |
| T-2.11 | Worker del outbox + tests | T-2.6 | Hecha: `SqlOutboxWriter` (misma transacción), `OutboxDispatcher` con `FOR UPDATE SKIP LOCKED`, savepoint por evento, backoff exponencial y límite de reintentos **[H]**. Solo reclama tipos con handler. Purga periódica de eventos entregados (>30 días) y contadores (>1 día). Proceso `python -m ecovision.bootstrap.worker`. Tests: rollback sin evento, entrega única, reintentos aislados y 4 workers en paralelo sin duplicados. Sin handlers todavía (llegan con F3). |
| T-2.12 | `anti_abuse`: limitador de frecuencia, idempotencia; spike del desafío *proof-of-work* accesible | T-2.6 | Parcial: limitador de ventana fija en PostgreSQL (migración 0004, upsert atómico verificado con concurrencia). Login: 10 por IP cada 15 min; `locate`: 60 por IP por minuto. 429 `RATE_LIMITED` con `Retry-After`. Las IP solo se guardan como HMAC. **Movido a F3:** idempotencia (la usa `POST /reports`) y spike del desafío *proof-of-work*. Con proxy: uvicorn con `--proxy-headers --forwarded-allow-ips=<proxy>` (ARCHITECTURE §10.1). Corrección de seguridad: sin IP conocida, el login limita por cuenta en lugar de usar un contador común `unknown` (test incluido). |
| T-2.13 | CI: lint, tipos, import-linter, tests con PostGIS, migraciones, auditoría y **control de licencias** de dependencias, escaneo de secretos | T-2.5, T-2.6 | Parcial: control de licencias hecho como test (`test_dependency_licenses.py`, solo biblioteca estándar; rechaza GPL/AGPL/SSPL/BUSL o licencias sin identificar, admite LGPL). `.github/workflows/backend.yml` escrito (lint, tipos, import-linter, migraciones, SeaweedFS + bucket, tests y pip-audit). **No ejecutado en GitHub** porque aún no hay repositorio remoto. Escaneo de secretos: `.github/workflows/secrets.yml` (gitleaks 8.30.1 con checksum verificado, historial completo) y `.gitleaks.toml` (excepción para los marcadores de `.env.example`). Verificado en local: 5 commits sin secretos. **Hecha salvo la ejecución en GitHub.** |
| T-2.14 | Spike del mapa base: extracto PMTiles, tamaño, peticiones *range* desde SeaweedFS, fuentes y sprites (ADR-0014) | T-2.2 | Hecha (salvo fuentes, sprites y CORS → F4): recorte de Medellín con go-pmtiles 1.31.2 (build del 2026-11-16, bbox de los límites oficiales) = **10,0 MB**, MVT de zoom 0 a 15. Servido desde el bucket `tiles` de SeaweedFS con lectura anónima solo en ese bucket: range anónimo → 206; escritura anónima → 403; fotos privadas siguen en 403. Tesela z14 de Tejelo leída por HTTP con calles, edificios, uso del suelo, agua y lugares. `init-storage` crea `tiles` y `upload-basemap` sube el recorte (valida la firma PMTiles v3). Test de permisos del bucket. **Corrección:** SeaweedFS se quedaba sin volúmenes al crear buckets (máximo por defecto 8) → `-volume.max=64`. Pendiente para F4: fuentes y sprites autoalojados y CORS del bucket para el navegador. Valle de Aburrá sin medir (faltan sus límites). |

## F3 — Portal ciudadano

**F3 iniciada el 2026-11-17** (backend de reportes). Las filas sin estado están pendientes.

| ID | Tarea | Depende |
|---|---|---|
| T-3.1 | Módulo reports: dominio (Report, PublicCode, estados, RN-01..09, RN-26..31) + tests | T-2.8 | **Hecha:** código público Crockford tolerante al dictado (O→0, I/L→1), descripción en texto plano con máximo 500, subtipo solo en especiales (`UNKNOWN` por defecto), proyección pública que nunca muestra un pendiente como confirmado (RN-31), máximo 3 fotos **[H]**. |
| T-3.2 | Reports: casos de uso de envío, consulta y fotos del ciudadano + repositorio + tests de integración | T-3.1, T-2.7, T-2.12 | **Hecha:** migración 0006 (catálogo de 5 categorías, reportes, fotos, historial append-only, idempotencia). `SubmitReport`: idempotencia de 24 h; `reporter_token` derivado por HMAC de la clave, de modo que un reenvío recupera el mismo token y solo se guarda su hash; territorio asignado en el servidor; la cobertura se comprueba antes de guardar la foto; ubicación pública en celda de 50 m **[H]**. `GetPublicReport` y `AddReporterPhoto` (token, abierto, NEEDS_INFO → UNDER_REVIEW). Carrera de claves iguales resuelta reintentando. |
| T-3.3 | Endpoints públicos: categorías, locate, reports | T-3.2 | **Hecha:** `GET /api/v1/categories`, `POST /api/v1/reports` (multipart, `Idempotency-Key`), `GET /api/v1/reports/{code}`, `POST /api/v1/reports/{code}/photos` (`X-Reporter-Token`). Límites: 10 por IP y 5 por dispositivo cada hora; 20 fotos por IP. Tope de 12 MB por Content-Length (413). Respuesta pública sin ubicación exacta, sin fotos sin moderar y sin hashes (tests). Verificado contra la API en contenedor: Tejelo → 422 `OUT_OF_COVERAGE` (cobertura pendiente de Q-4). `GET /api/v1/coverage` hecho (territorios activos con bbox; la portada avisa dónde se reciben reportes). Límite de 12 MB también en el proxy, incluidos los cuerpos sin Content-Length. Desafío antibots **aplazado por DP-10** hasta tener datos del piloto. |
| T-3.4 | Frontend `citizen-web` | T-3.3 | **Hecha:** Vite 8, React 19, TypeScript 7, Tailwind 4 y MapLibre 6. Navegación propia (sin react-router) y cliente HTTP escrito a mano para 4 endpoints. **Desviación justificada del ADR-0009:** `admin-web`, `packages/ui` y `packages/api-client` se crean en F4, cuando haya un segundo consumidor. |
| T-3.5 | Componentes accesibles base | T-3.4 | **Hecha:** botones de 48 px o más, foco visible, título que recibe el foco en cada paso, alertas anunciadas (`role=alert/status`), enlace "Ir al contenido" y control de tamaño de texto (A, A+, A++) recordado. Contrastes medidos ≥ 5:1 (botones 7,13:1). |
| T-3.6 | Flujo de 4 pasos + advertencia + borrador + compresión | T-3.5 | **Hecha:** categorías desde la API; advertencia de residuos especiales (RN-27, RN-28) con subtipo opcional (DP-2); enlace a animales muertos (RN-32, sin datos); cámara y galería con vista previa; compresión a 1600 px en el dispositivo; mapa con GPS solo al pulsar, alternativa con botones (Norte, Sur, Este, Oeste) y confirmación de barrio y cobertura; comentario de hasta 500 caracteres; consentimiento de IA no premarcado (DP-7); borrador en IndexedDB que conserva la foto y la clave de idempotencia. |
| T-3.7 | Confirmación (código) y consulta por código | T-3.6 | **Hecha:** código grande con copiar y compartir; token guardado en el dispositivo; consulta en `/r/{código}` con estado (siempre con texto) e historial. |
| T-3.8 | PWA | T-3.6 | **Hecha:** manifiesto e icono; service worker que precachea solo la cáscara (249 KiB). El mapa (~1 MB) queda fuera del precache para no gastar datos, y la API y las teselas nunca se cachean. Portada de 75,7 KB gzip; el mapa se carga solo en el paso 3. |
| T-3.9 | E2E Playwright + axe del recorrido prioritario | T-3.7 | **Hecha (local):** 5 E2E en móvil emulado con el Edge del sistema: recorrido completo con corte de red y reintento con la misma clave, borrador tras recargar, advertencia de residuos especiales, tamaño de texto y mapa real (sin errores, teselas 206 y no en blanco). axe WCAG 2.2 AA en cada paso. Más 6 tests de Vitest. **En CI:** job `e2e` de `frontend.yml` con el stack completo tras el proxy y Chromium; el test del mapa se omite sin mapa base. Verificados también contra la build de producción tras el proxy con la CSP estricta (5/5). |
| T-3.11 | Proxy Caddy: PWA + `/api` + `/tiles` en un solo origen, 12 MB, CSP estricta y cabeceras de seguridad; IP real del cliente | T-3.8 | **Hecha:** `infra/proxy` (Caddy 2.11, Apache-2.0) con la PWA compilada (multi-stage). `/tiles` solo admite GET/HEAD; `/media-private` nunca se sirve. uvicorn confía en `X-Forwarded-For` solo desde la IP fija de Caddy (172.30.57.10). Verificado: un XFF falsificado se ignora por el proxy y en llamada directa. HTTPS automático con `SITE_ADDRESS`. |
| T-3.10 | Prueba con usuarios reales (≥ 5) usando un prototipo con datos sintéticos e informe | T-3.9 |

## F4 — Mapa, participación y moderación (MVP)

| ID | Tarea | Depende |
|---|---|---|
| T-4.1 | Módulo monitoring: CriticalPoint, estados, reapertura, RN-10..14 + tests | T-3.1 |
| T-4.2 | Módulo interventions (mínimo) + eventos hacia monitoring + tests | T-4.1 |
| T-4.3 | Módulo validation (RN-15..17) + endpoints + tests | T-3.2, T-4.1 |
| T-4.4 | Endpoints de mapa, lista y ficha con proyección pública de estados (RN-31) | T-4.1 |
| T-4.5 | citizen-web: mapa, lista equivalente, ficha, "Ayudar a mi comunidad" | T-4.4, T-2.14 |
| T-4.6 | Endpoints admin: moderación, cola priorizada por categoría especial (RN-29), puntos, verificación, intervenciones, auditoría | T-4.1..3 |
| T-4.7 | admin-web: login + TOTP, dashboard, tabla de reportes, verificación, moderación de fotos, intervenciones | T-4.6 |
| T-4.8 | Analytics básico: vistas y dashboard (sin contar reportes pendientes como puntos críticos) | T-4.1 |
| T-4.9 | E2E del ciclo de vida completo y tests de contrato de privacidad | T-4.5, T-4.7 |
| T-4.10 | Staging en la etapa 1 de ADR-0013 (solo datos sintéticos) + copia de seguridad y restauración probadas | T-4.9, T-1.14 (G3b) |

Las tareas de F5 a F8 se detallarán al cerrar F4. F8a requiere la puerta G4.
