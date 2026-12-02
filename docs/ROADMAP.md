# Roadmap — EcoVision Medellín

**Estado:** revisión 2 · **Fecha:** 2026-11-17
Se respetan las 8 fases del documento maestro, con tres ajustes justificados (marcados con ⚠️). No se avanza de fase sin cumplir los criterios de aceptación de la anterior (principio 7 del documento maestro).

## Puertas de bloqueo (instrucción del responsable, 2026-11-17)

> **Actualización del 2026-11-17:** DP-5 resuelta (responsable: persona natural promotora) y DP-6 aplazada hasta tener el proyecto en local. **La implementación local (F2, etapa 0) queda desbloqueada**, con coste cero y solo datos sintéticos. El inicio efectivo de F2 se confirma con el responsable. El despliegue remoto sigue bloqueado (G3b) y los datos reales también (G4).

| Puerta | Condición | Desbloquea |
|---|---|---|
| **G1 — Arquitectura aprobada** ✅ **Superada (2026-11-17)** | ADRs técnicos aceptados; DP-1, DP-2 y DP-8 decididos | Diseño detallado restante de F1 |
| **G2 — Licencias** ✅ **Superada (2026-11-17)** | DP-3 (Apache-2.0) y DP-4 (RF-DETR + D-FINE) aprobados | T-2.1 (repositorio con LICENSE) y F5a, a falta de G3 |
| **G3 — Responsable legal** ✅ **Superada (2026-11-17)** | DP-5 resuelta; el responsable autoriza la etapa 0 y aplaza DP-6 | **F2 en local** (etapa 0: coste cero, datos sintéticos) |
| **G3b — Presupuesto de despliegue** | DP-6 aprobada con precios verificados el día de la decisión | Etapas 1 y 2 de ADR-0013 (cualquier servidor remoto) |
| **G4 — Go/no-go de privacidad** | Lista de PRIVACY_COMPLIANCE §6 completa | Cualquier dato personal real: etapa 2 de ADR-0013 y piloto F8a |

```
F1 Arquitectura ─► F2 Infra+Backend ─► F3 Portal ciudadano ─► F4 Mapa+Participación+Moderación (=MVP)
                                                                  │
                                         ┌────────────────────────┼─────────────────────────┐
                                         ▼                        ▼                         ▼
                              F8a Piloto temprano ⚠️     F5a IA línea base (sombra)   F6 Geo/ambiental (investigación)
                                         │                        │
                                         └──────► F5b IA con datos locales ◄─┘
                                                          │
                                              F7 Intervenciones completas + analítica + notificaciones
                                                          │
                                              F8b Piloto ampliado y expansión
```

## F1 — Investigación y planificación *(en curso)*
**Entregables:** `REQUIREMENTS_ANALYSIS.md`, `EXTERNAL_SOURCES.md`, `ARCHITECTURE.md`, `DOMAIN_MODEL.md`, `DATABASE_DESIGN.md`, `API_DESIGN.md`, `PRIVACY_COMPLIANCE.md`, `ROADMAP.md`, `TASKS.md`, `adr/`.
**Criterios de aceptación:**
- ✅ Q-1, Q-2, Q-3 y Q-5 respondidas e incorporadas (incluidas DP-1 a DP-4). ⛔ Q-6 pendiente (DP-5, DP-6).
- ✅ G1, G2 y G3 superadas. G3b (presupuesto) aplazada hasta tener el proyecto en local.
- Mapa base elegido (T-1.6) y proveedor de almacenamiento S3 preseleccionado.

## F2 — Infraestructura y backend base
**Depende de:** F1 y las puertas G1, G2 y G3 (superadas). **Prioridad:** crítica. **Estado: ✅ CERRADA el 2026-11-17** (etapa 0 de ADR-0013: local, coste 0, datos sintéticos).

**Verificación de los criterios (2026-11-17):**
- ✅ `docker compose up` desde cero levanta db, storage, migrate, api y worker; `/ready` → 200 con BD y S3 (verificado en un proyecto desechable).
- ✅ Importación oficial: Tejelo (0504) → Castilla (05). Lo cubre un test de integración, que se omite si los datos no están importados.
- ✅ Login con Argon2id, cookie y CSRF, y RBAC territorial con tests (Castilla cubre Tejelo, no Robledo). Bloqueo resistente a concurrencia.
- ✅ Foto con EXIF GPS guardada sin metadatos (test contra SeaweedFS). `UNSUPPORTED_MEDIA_TYPE` → 415 (test). El endpoint de subida llega en F3.
- ✅ CI: workflows escritos y verificados en local (80 tests, lint, tipos, 6 contratos, pip-audit, licencias, gitleaks, imagen Docker). En verde en GitHub desde el 2026-12-01.
- Movido a F3, con justificación en TASKS: UoW/EventBus (primer evento entre módulos), idempotencia, desafío antibots, categorías y proxy. A F4: fuentes, sprites y CORS del mapa.
**Alcance:** repositorio y monorepo; Docker Compose (PostGIS, almacenamiento S3, API, worker, proxy); esqueleto hexagonal con `shared/` e import-linter; Alembic con schemas y roles; módulo **identity** (login, sesiones, RBAC territorial, CLI del primer admin); módulo **geospatial** (importación de barrios y comunas de Medellín, `locate`); `shared/media` (validación y recodificación de imágenes); `audit`; `outbox` + worker; CI completo.
**Criterios de aceptación:**
- `docker compose up` levanta todo y `/ready` responde OK.
- Importación real desde la fuente oficial: Tejelo (`0504`) queda asignado a la comuna 05. Un test de integración comprueba que un punto dentro del polígono de Tejelo devuelve Tejelo.
- Login del personal con Argon2id, sesión en cookie y CSRF. Tests de autorización territorial (un moderador de la comuna 5 no ve la comuna 7).
- Una imagen con EXIF GPS se guarda sin metadatos (test). Un archivo no imagen se rechaza con 415.
- CI en verde: lint, tipos, import-linter, tests unitarios y de integración contra PostGIS, migraciones sobre una base vacía.

## F3 — Portal ciudadano: reporte
**Estado: 🟡 en curso desde el 2026-11-17.** Backend (T-3.1 a T-3.3) y PWA ciudadana (T-3.4 a T-3.9) hechos y verificados en local. También hechos: `GET /coverage`, proxy de producción (T-3.11) y E2E en CI. Antibots aplazado (DP-10). Cobertura del piloto decidida (Q-4: solo Tejelo) y activada. Pendiente: **prueba con al menos 5 usuarios reales (T-3.10)**, que requiere personas y no se puede automatizar.
**Depende de:** F2. **Prioridad:** crítica.
**Alcance:** `citizen-web` (PWA): inicio con las 3 acciones, flujo de 4 pasos con las 5 categorías, advertencia de seguridad para residuos especiales (RN-27, RN-28), pantalla informativa para animales muertos (RN-32), casilla opcional de consentimiento para la IA (RN-33), cámara/galería con alternativa, GPS con alternativa manual en el mapa, borrador en IndexedDB, compresión en el cliente, código del reporte (copiar y compartir), consulta por código, control de tamaño de texto. Backend: `POST /reports`, `GET /reports/{code}`, `POST /reports/{code}/photos`, categorías, cobertura, antiabuso e idempotencia.
**Criterios de aceptación:**
- E2E (Playwright, viewport móvil) del recorrido prioritario sin errores de axe-core (WCAG 2.2 AA automatizable).
- Funciona sin GPS (manual) y sin cámara (galería).
- Un reenvío con la misma `Idempotency-Key` no duplica el reporte. Un fallo de red conserva el borrador.
- Revisión manual de accesibilidad: teclado, lector de pantalla (TalkBack/VoiceOver) y zoom al 200 %.
- **Prueba con al menos 5 personas** de distinta experiencia digital, incluidos adultos mayores. Se mide el tiempo del recorrido (meta < 1 minuto, UX §11) y se documentan los hallazgos.

## F4 — Mapa, participación y moderación (cierre del MVP)
**Depende de:** F3. **Prioridad:** crítica. **Estado:** en curso. Backend hecho: moderación, puntos críticos, intervenciones mínimas, verificación de limpieza, moderación de fotos, validaciones ciudadanas, indicadores básicos y mapa, lista y ficha públicos, con el ciclo de vida completo probado de punta a punta por HTTP. Interfaz ciudadana del mapa, la ficha y «Ayudar a mi comunidad» hecha (T-4.5). `admin-web` hecho (sesión con TOTP para ADMIN, resumen, reportes, puntos críticos, limpiezas y verificación). TOTP para ADMIN hecho. E2E del ciclo completo con ambas interfaces hecho (T-4.9). Falta: staging (T-4.10, requiere G3b) y la prueba con usuarios (ver T-4.1 a T-4.10).
**Alcance:** mapa público (bbox, clustering, colores con icono y texto), vista de lista equivalente, fichas, "Ayudar a mi comunidad" y validaciones; `admin-web`: dashboard básico, tabla de reportes, verificación con candidatos a duplicado, moderación de fotos, módulo **monitoring** (puntos críticos y verificación de limpieza) e **interventions mínimo** ⚠️ (registrar, iniciar y completar con fotos antes/después); historial y auditoría visibles; TOTP para ADMIN.
**Criterios de aceptación:**
- Recorrido completo probado de punta a punta: reporte → aceptación → punto rojo → intervención → limpieza por verificar → verificación → verde → nuevo reporte → reapertura con reincidencia = 1.
- Las validaciones nunca cambian el estado (test).
- Todo cambio de estado deja historial y entrada de auditoría (test).
- La lista y el mapa muestran los mismos elementos para el mismo filtro (test).
- Ninguna respuesta pública contiene la ubicación exacta, fotos sin aprobar ni hashes (test de contrato).
- Los reportes pendientes aparecen como "Pendiente de verificación", sin fotos, y no se cuentan como puntos críticos (RN-31, test).
- Despliegue de staging (etapa 1 de ADR-0013, solo datos sintéticos; requiere G3b) con copia de seguridad y restauración probadas.

> ⚠️ **Ajuste 1:** el registro mínimo de intervenciones se adelanta de F7 a F4. Sin él, el MVP no puede cubrir los estados 4-5 que el propio documento incluye en "Gestión de estados e historial".

## F8a — Piloto temprano en Tejelo ⚠️
**Depende de:** F4 + puerta **G4** (go/no-go de privacidad, PRIVACY_COMPLIANCE §6) + presupuesto de la etapa 2 de ADR-0013 aprobado.
**Alcance:** operación real con moderadores de la comunidad, materiales de difusión, soporte y medición.
**Criterios de aceptación:** reportes reales recibidos y moderados; métricas de uso (tasa de finalización del flujo, tiempo medio, porcentaje de envíos con GPS frente a manual, tasa de rechazo); encuesta de usabilidad; incidentes documentados.

> ⚠️ **Ajuste 2:** el documento sitúa el piloto en la fase 8. Se propone un **piloto temprano** con el MVP porque la IA necesita fotos locales (no hay datasets colombianos) y el uso real valida los supuestos de UX antes de invertir en IA o satélite. La decisión es del equipo.

## F5 — Inteligencia artificial ⚠️ (dividida en dos tramos)
**F5a — Línea base en modo sombra** (en paralelo con F8a). **Depende de:** F4 y la puerta G2 (ADR-0007, DP-4). **Estado (2026-12-02):** la tubería está hecha (T-5.1): motor, módulo detection, evento, worker y «Sugerencia automática» con la calidad de la foto. Falta el detector (T-5.2 y T-5.3), que espera el permiso de descargas y la decisión sobre la GPU y el dataset, y el conjunto de prueba local (T-5.4, bloqueado por G4).
- `ai-engine` sin estado, módulo **detection**, outbox → análisis; resultados visibles solo para moderadores.
- Candidato principal: RF-DETR Nano a Large (Apache-2.0 en código y pesos). Comparación: D-FINE con checkpoints entrenados solo con COCO. **Ultralytics excluido.** Ajuste con datasets de licencia verificada.
- **Aceptación:** contrato HTTP probado; si el motor está caído, el flujo ciudadano sigue funcionando (test); se guarda la versión del modelo en cada resultado; las métricas sobre un conjunto de prueba local inicial (≥ N imágenes etiquetadas **[H]**) quedan publicadas en el repositorio.

**F5b — Modelo con datos locales.** **Depende de:** F8a (dataset local con consentimiento específico y opcional para entrenar la IA, DP-7).
- Etiquetado, entrenamiento, evaluación y comparación con la línea base.
- Uso en la priorización solo si supera umbrales acordados de precisión y recall. Comparación antes/después experimental.
- **Aceptación:** mejora medible frente a F5a en el conjunto de prueba local congelado; tarjeta del modelo (datos, licencia, límites, sesgos) publicada.

> ⚠️ **Ajuste 3:** la IA se divide en dos porque entrenarla antes de tener datos locales produciría un modelo sin validez para el contexto de Medellín.

## F6 — Integración geográfica y ambiental
**Depende de:** F2 (territorios). Puede investigarse en paralelo desde F4.
**Alcance:** confirmación de licencias (MEData, GeoMedellín, DANE MGN, Copernicus); importación de los municipios del Valle de Aburrá; módulo **environmental**: primer indicador ambiental por territorio solo si se demuestra su utilidad (p. ej., cobertura vegetal desde Sentinel-2); evaluación de las ortofotos de la Alcaldía.
**Aceptación:** cada fuente integrada tiene licencia verificada, prueba automatizada contra la fuente real y ficha en `EXTERNAL_SOURCES.md`; ningún indicador se presenta sin definición ni sin advertencia de resolución.

## F7 — Intervenciones completas, analítica y notificaciones
**Depende de:** F4 (y F8a para tener datos).
**Alcance:** organizaciones y rol `ORG_OPERATOR`, analítica completa (series, reincidencia, tiempo de resolución, normalización por población), módulo **notifications** (canales según Q-11), exportaciones.
**Aceptación:** cada indicador tiene una definición escrita y una prueba con datos de ejemplo; la normalización usa una fuente oficial de población documentada; las notificaciones son idempotentes y reintentables.

## F8b — Piloto ampliado y expansión
**Alcance:** evaluación del piloto, mejoras y activación de nuevos barrios o comunas por configuración (`reporting_enabled`), sin cambios de código. Revisión de capacidad (ADR-0010: teselas vectoriales si hace falta).
**Aceptación:** activar un barrio nuevo no requiere desplegar código; informe de evaluación del piloto publicado.

## Prioridades (MoSCoW para el MVP)

| Must | Should | Could | Won't (por ahora) |
|---|---|---|---|
| Reporte anónimo de 4 pasos con 5 categorías y advertencia para residuos especiales, código de consulta, mapa + lista, validaciones, moderación, estados e historial, intervención mínima, privacidad de fotos, antiabuso, auditoría, WCAG 2.2 AA | TOTP para admin, dashboard básico, candidatos a duplicado, borrador sin conexión | Búsqueda por dirección (Q-16), compartir el reporte por WhatsApp (enlace) | Cuentas ciudadanas (salvo que Q-7 diga lo contrario), notificaciones, IA visible al ciudadano, satélite, app nativa, microservicios |
