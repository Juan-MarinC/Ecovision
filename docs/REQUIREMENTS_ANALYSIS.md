# Análisis de requisitos — EcoVision Medellín

**Fase:** 1 (arquitectura y planificación) · **Estado:** revisión 2, con decisiones del responsable del proyecto · **Fecha:** 2026-11-17
**Fuentes analizadas:** `PROJECT_MASTER.md` v1.0, `UX_UI_DESIGN.md` v1.0, prompt maestro, respuestas del responsable del proyecto (2026-11-17).

Convención: **[D]** = decisión propuesta en esta fase (requiere aprobación); **[H]** = hipótesis o valor inicial configurable que debe calibrarse en el piloto; **[Q-n]** = pregunta abierta (ver §4); **[DP-n]** = decisión pendiente surgida en la revisión 2 (ver §0.2).

---

## 0. Registro de decisiones

### 0.1 Decisiones tomadas

| ID | Fecha | Decisión | Efecto en la documentación |
|---|---|---|---|
| **Q-1** | 2026-11-17 | **APROBADO.** Reporte y Punto crítico son conceptos independientes. Un punto crítico puede tener varios reportes, evidencias y confirmaciones. La interfaz ciudadana no expone esta complejidad. | ADR-0002 → Aceptado. DOMAIN_MODEL §3.4 (proyección pública única). |
| **Q-2** | 2026-11-17 | **Categorías definitivas:** (1) Basura acumulada, (2) Escombros y residuos de construcción, (3) Muebles y residuos voluminosos, (4) Residuos especiales, (5) Otros residuos. Muebles y voluminosos se unifican. Los residuos especiales llevan advertencias y reglas propias. | DOMAIN_MODEL §2.1.1 (reglas de clasificación y precedencia), RN-26..RN-30; DATABASE_DESIGN `waste_categories`; API `/categories`. Ver DP-1 y DP-2. |
| **Q-3** | 2026-11-17 | **APROBADO CON CONDICIONES.** El reporte nuevo aparece de inmediato en el mapa como "Pendiente de verificación". Las fotos no son públicas hasta que se moderan. La ubicación pública puede ser aproximada. Un reporte pendiente **no** es un punto crítico confirmado. | ADR-0011 → Aceptado con condiciones. DOMAIN_MODEL §3.4 y RN-31; API §2.3; analytics no cuenta reportes pendientes como puntos críticos. |
| **Q-5** | 2026-11-17 | **Preferencia por open source**, para que otras comunidades puedan usarlo y adaptarlo. La licencia definitiva se elige tras comparar Apache-2.0 y alternativas. **No se integra Ultralytics YOLO** hasta resolver su compatibilidad de licencia. Hay que evaluar detectores alternativos verificando las licencias del código **y** de los pesos. | ADR-0012 (licencia del proyecto, propuesto); ADR-0007 revisado con licencias verificadas. Ver DP-3 y DP-4. |
| **DP-1** | 2026-11-17 | Nombre visible de la categoría 4: **"Residuos peligrosos o especiales"**, con la ayuda "Electrónicos, pilas, llantas, químicos, aceites, medicamentos, jeringas". Código `SPECIAL_HAZARDOUS`. | DOMAIN_MODEL §2.1.1; DATABASE_DESIGN (datos iniciales). |
| **DP-2** | 2026-11-17 | **Subtipo opcional** en residuos peligrosos o especiales, con "No estoy seguro" (`UNKNOWN`) por defecto. | DOMAIN_MODEL §2.1; DATABASE_DESIGN `special_subtype`; API `POST /reports`. |
| **DP-3** | 2026-11-17 | Licencia del código **Apache-2.0**; documentación **CC BY 4.0**; datos y modelos con licencia por artefacto. | ADR-0012 → Aceptado. |
| **DP-4** | 2026-11-17 | Detectores a evaluar en F5a: **RF-DETR Nano a Large** (principal) y **D-FINE con pesos entrenados solo con COCO** (comparación). Ultralytics excluido. | ADR-0007 → Aceptado. |
| **DP-7** | 2026-11-17 | Las fotos ciudadanas se publican, tras moderarlas, bajo **CC BY 4.0**. El uso para **entrenar la IA** requiere un consentimiento **aparte, opcional y revocable**. | PRIVACY_COMPLIANCE §5; RN-33. El texto final de los términos sigue sujeto a revisión legal. |
| **DP-8** | 2026-11-17 | **Animales muertos: tratamiento delicado.** No son un residuo más: pueden ser mascotas de vecinos. Salen de las 5 categorías. Desde un enlace discreto en el paso 1 ("¿Encontraste un animal muerto?") se abre una pantalla informativa respetuosa que orienta hacia el canal oficial. **EcoVision no guarda foto, ubicación ni registro, y nada aparece en el mapa.** | DOMAIN_MODEL §2.1.1 y RN-32; tarea T-1.18 (verificar el canal oficial). |
| **DP-9** | 2026-11-17 | Mapa base: extracto **Protomaps/PMTiles** del Valle de Aburrá autoalojado en producción; OpenFreeMap solo en desarrollo. | ADR-0014 → Aceptado. |
| **DP-5** | 2026-11-17 | **Responsable del tratamiento: el promotor del proyecto, como persona natural** (opción A de PRIVACY_COMPLIANCE §2). | PRIVACY_COMPLIANCE §2 (implicaciones). La política, el aviso y los términos (T-1.15) deben redactarse y revisarse legalmente antes de tratar datos reales (puerta G4). |
| **DP-6** | 2026-11-17 | **Aplazada.** El presupuesto de despliegue se decidirá cuando el proyecto funcione en local. La etapa 0 (local, coste cero, datos sintéticos) no requiere presupuesto. | ADR-0013 (historial); ROADMAP: la puerta G3 se divide en G3 (local) y G3b (despliegue remoto). |
| **Q-4** | 2026-11-17 | **Durante el piloto solo se aceptan reportes en Tejelo** (barrio 0504, comuna 5). Fuera de esa zona, la portada y el paso 3 avisan con amabilidad. Ampliar a la comuna o a otros barrios se hace por configuración (`set-reporting`), sin cambios de código. | Cobertura activada y verificada de punta a punta tras el proxy (Tejelo acepta; Boyacá, barrio vecino, no). |
| **DP-10** | 2026-11-17 | **Antibots aplazado** hasta después de la prueba con usuarios (T-3.10). Protecciones vigentes: límites por IP y dispositivo, idempotencia, moderación previa a la publicación y hash de imágenes. Se implementa si el piloto muestra spam automatizado. | TASKS T-3.3; ROADMAP F3. |
| **G1** | 2026-11-17 | ADRs técnicos 0001, 0003, 0004, 0005, 0006, 0008, 0009 y 0010 **aceptados**. Con DP-8 decidido, la **puerta G1 queda superada**. | adr/README; ROADMAP. |
| **G3** | 2026-11-17 | Primero se mantuvo bloqueada, incluido el desarrollo local. Tras DP-5 y el aplazamiento de DP-6, **queda resuelta para el desarrollo local** (etapa 0). El despliegue remoto pasa a la puerta G3b (requiere DP-6). | ROADMAP; TASKS. |
| **Q-6** | 2026-11-17 | **PENDIENTE DE DEFINICIÓN FORMAL.** Iniciativa independiente con piloto en Tejelo, minimización de datos y reportes sin registro. Antes del lanzamiento público hay que definir el responsable del tratamiento, revisar las obligaciones legales colombianas y documentar las medidas de privacidad. Hosting: proponer una prueba económica con límites de consumo, **sin contratar ni asumir servicios de pago**. | Nuevo `PRIVACY_COMPLIANCE.md`; ADR-0013 (despliegue de prueba, propuesto). **La implementación sigue bloqueada** (ROADMAP, TASKS). Ver DP-5 y DP-6. |

### 0.2 Decisiones pendientes del responsable del proyecto

| ID | Decisión | Propuesta | Bloquea |
|---|---|---|---|
| ~~DP-1~~ | ✅ Decidido (§0.1). Nombre visible de la categoría 4. En la normativa colombiana, "residuo sólido especial" (Decreto 1077/2015, art. 2.3.2.1.1) incluye residuos que por **tamaño o volumen** no recoge el servicio ordinario. Eso se solapa con "Muebles y residuos voluminosos". | Mostrar **"Residuos peligrosos o especiales"** con la ayuda "Electrónicos, pilas, llantas, químicos, aceites, medicamentos, jeringas". El código interno sería `SPECIAL_HAZARDOUS`. | Textos de la interfaz (F3) |
| ~~DP-2~~ | ✅ Decidido (§0.1). ¿Subtipo opcional dentro de residuos especiales (electrónicos, llantas, químicos/aceites, medicamentos/riesgo biológico, asbesto, otro/no sé)? | Sí, opcional, con "No estoy seguro" por defecto. Ayuda a moderar sin añadir pasos obligatorios. | F3 |
| ~~DP-3~~ | ✅ Decidido (§0.1). Licencia del proyecto (ADR-0012). | **Apache-2.0** para el código, **CC BY 4.0** para la documentación y licencias de datos por dataset. Alternativa: AGPL-3.0 si se prioriza que las mejoras en servicios web vuelvan a la comunidad. | Inicializar el repositorio (T-2.1) |
| ~~DP-4~~ | ✅ Decidido (§0.1). Detector candidato para la evaluación de F5a (ADR-0007). | **RF-DETR (tamaños Nano a Large, Apache-2.0 en código y pesos)** como candidato principal. D-FINE o RT-DETR solo con checkpoints entrenados únicamente con COCO. Ultralytics excluido. | F5a |
| ~~DP-5~~ | ✅ Decidido (§0.1): persona natural promotora. Responsable del tratamiento de datos personales: persona natural promotora, entidad sin ánimo de lucro creada para ello, o una organización aliada. | Ver `PRIVACY_COMPLIANCE.md` §2. Requiere asesoría legal. | Lanzamiento público, piloto (F8a) y cualquier dato real |
| **DP-6** | ⏸ Aplazada hasta tener el proyecto en local (§0.1). Presupuesto y etapa de despliegue (ADR-0013). | Etapa 0 local (coste 0) → Etapa 1 prueba con datos **sintéticos** en un nivel gratuito → Etapa 2 piloto en un VPS de precio fijo, solo tras resolver DP-5 y aprobar el presupuesto. | F2 (según instrucción del responsable) |
| ~~DP-7~~ | ✅ Decidido (§0.1). Licencia de las fotos ciudadanas: qué licencia otorga quien reporta (p. ej., CC BY 4.0 para publicación) y consentimiento separado y opcional para entrenar la IA. | Fijarlo en los términos de uso (ver `PRIVACY_COMPLIANCE.md` §5). | F3 (texto de términos), F5b |
| ~~DP-9~~ | ✅ Decidido (§0.1). Mapa base (ADR-0014). | Extracto **Protomaps/PMTiles** del Valle de Aburrá autoalojado en producción, con OpenFreeMap solo para desarrollo. Coste cero y sin enviar datos de navegación a terceros. | F4 (mapa) |
| ~~DP-10~~ | ✅ Decidido (§0.1): aplazado. Desafío antibots (*proof-of-work* invisible) en el envío de reportes. | **Aplazarlo hasta después de la prueba con usuarios.** Ya hay límites por IP y por dispositivo, idempotencia, moderación obligatoria antes de publicar fotos y detección de imágenes repetidas (hash). Para un piloto de un barrio es suficiente. El desafío añade código en cliente y servidor y cierto coste de batería en móviles de gama baja. Se implementa si el piloto muestra spam automatizado. | F8a |
| ~~DP-8~~ | ✅ Decidido (§0.1), con tratamiento delicado distinto de la propuesta inicial. Animales muertos en vía pública. | La propuesta inicial ("Otros residuos") se descartó. | — |

## 1. Contradicciones detectadas

| # | Contradicción | Dónde | Propuesta |
|---|---|---|---|
| C1 | **Categorías distintas.** El documento maestro define 5 (Basura acumulada, Escombros, Muebles y objetos abandonados, Residuos voluminosos, Otros). El de UX/UI define 4 y omite "Residuos voluminosos". Además, "muebles" y "voluminosos" se solapan. | Maestro §5 Mód.1 · UX §4 Paso 1 | ✅ **Resuelta (Q-2, DP-1, DP-2):** 5 categorías definitivas con reglas de precedencia (DOMAIN_MODEL §2.1.1). Catálogo en base de datos. Los animales muertos quedan fuera de las categorías y tienen tratamiento propio (DP-8). |
| C2 | ✅ **Resuelta (Q-1).** **El modelo de 7 estados mezcla dos conceptos.** Los estados 1-2 y 7 (nuevo, en verificación, rechazado/duplicado) describen un *reporte ciudadano*. Los estados 3-6 (confirmado, en intervención, limpieza pendiente, solucionado) describen un *lugar* que acumula varios reportes, intervenciones y reincidencias. Si un solo objeto lleva los 7 estados, no se pueden modelar duplicados, reincidencia ni varios reportes sobre el mismo punto. | Maestro §8, §5 Mód.2 y Mód.5 | **[D]** Separar `Report` (reporte) de `CriticalPoint` (punto crítico). Ver ADR-0002. El estado público de 7 valores se conserva como **proyección** para el ciudadano. |
| C3 | **4 colores para 7 estados.** No se dice qué color corresponde a "Nuevo" frente a "En verificación", a "Pendiente de verificar limpieza", ni a rechazado o duplicado. La capa "Puntos con reincidencia" tampoco es un estado. | Maestro §5 Mód.2 | Amarillo = nuevo o en verificación; Rojo = confirmado; Azul = en intervención o limpieza pendiente (con etiqueta de texto distinta); Verde = solucionado. Rechazado o duplicado: no se muestra en el mapa público. La reincidencia es un atributo (`recurrence_count > 0`) con su propio icono o etiqueta. |
| C4 | **El recorrido prioritario omite el paso "tipo de problema".** El flujo de 4 pasos empieza por la categoría, pero el recorrido crítico es: Reportar → Foto → Ubicación → Enviar. | Maestro §6 · UX §4 y §11 | Mantener los 4 pasos con la categoría primero, como documentan ambos documentos. La categoría debe ser un toque sobre iconos grandes. Que la IA sugiera la categoría después de la foto queda para una fase posterior y se valida con usuarios. |
| C5 | ✅ **Resuelta (Q-3).** **La capa "Reportes nuevos" es pública, pero hay que proteger rostros y placas.** Si el reporte se publica inmediatamente, su foto se expone sin moderación. | Maestro §5 Mód.2 y §9 · UX §9 | **[D]** El reporte nuevo aparece al instante como marcador (ubicación pública aproximada y categoría), sin foto. La foto se publica solo después de la moderación. Ver ADR-0011 y **[Q-3]**. |
| C6 | **Los estados 4-5 están en el MVP, pero el módulo de intervenciones está en la fase 7.** El MVP incluye "Gestión de estados e historial", lo que exige registrar al menos una intervención para pasar a "En intervención" y "Pendiente de verificar limpieza". | Maestro §10 y §11 | **[D]** Registro mínimo de intervenciones en el MVP (fase 4). Organizaciones, analítica de reincidencia y notificaciones quedan en la fase 7. |
| C7 | **"Solicitar información adicional" no es posible con reportes anónimos.** No hay canal de contacto con quien reportó. | UX §5 Pant.3 · Maestro §4.1 | **[D]** El mensaje se muestra al consultar el código del reporte. La persona puede añadir una foto con el `reporter_token` guardado en su dispositivo. Pendiente de **[Q-9]**. |
| C8 | **Fases de IA frente a datos.** La IA está en la fase 5, antes del piloto (fase 8), pero no existe un dataset de residuos en contexto urbano colombiano (ver `EXTERNAL_SOURCES.md` §3). Las fotos locales solo existirán después del piloto. | Maestro §11 | **[D]** Fase 5 en dos tramos: (a) línea base con modelo preentrenado y datasets públicos, en "modo sombra" (solo para moderadores). (b) Entrenamiento con datos locales después de un piloto temprano. Ver ROADMAP. |

## 2. Vacíos (requisitos no definidos)

| # | Vacío | Impacto | Tratamiento |
|---|---|---|---|
| V1 | Regla de **"nivel de prioridad"** de la tabla administrativa. | No se puede implementar sin una regla de negocio. | **[Q-8]**. Hasta definirla, el campo será `priority` manual y nullable. La única regla ya derivada de Q-2: los residuos especiales van primero en la cola de moderación (RN-29). |
| V2 | Regla para la **"ubicación pública aproximada"**: cuándo aplica y con cuánta precisión. | Privacidad, tanto de quien reporta como de viviendas. | **[H]** Siempre se publica una ubicación redondeada a una cuadrícula configurable. La ubicación exacta solo la ven los moderadores. **[Q-15]**. |
| V3 | **Cobertura territorial del piloto.** No se dice si se aceptan reportes fuera de Tejelo. | Afecta la validación del envío y el mensaje al usuario. | ✅ Resuelto (Q-4): solo Tejelo, configurable por territorio (`reporting_enabled`). |
| V4 | **Cuentas ciudadanas.** Se mencionan "colaboradores comunitarios", pero no si necesitan registrarse. | Afecta Identity, antispam y seguimiento. | **[D]** El MVP no tiene cuentas ciudadanas. Las validaciones son anónimas, con huella de dispositivo y límites de frecuencia. **[Q-7]**. |
| V5 | **Canales de notificación** (correo, SMS, WhatsApp, push). | Sin canal definido, el módulo no tiene casos de uso. | Fuera del MVP. **[Q-11]**. |
| V6 | **Alcance del módulo Environmental.** Solo se define como "información y clasificación ambiental". | Riesgo de duplicar responsabilidades con Geospatial o Detection. | **[D]** Environmental = capas e indicadores ambientales externos (satélite, datos abiertos) por territorio. Fase 6. **[Q-12]**. |
| V7 | **Regla de duplicados:** radio, ventana de tiempo y criterio de categoría. | La regla de negocio es necesaria. | **[H]** El sistema solo *sugiere* candidatos (proximidad + estado abierto + ventana temporal); la decisión es del moderador. Parámetros configurables. |
| V8 | **Reincidencia:** cuándo un reporte nuevo reabre un punto solucionado y cuándo crea uno nuevo. | Indicadores de reincidencia. | **[H]** Si un reporte aceptado está dentro del radio de un punto `RESOLVED`, el moderador decide entre reabrir (`recurrence_count + 1`) o crear un punto nuevo. |
| V9 | **Retención de fotos y datos personales**, y **consentimiento para entrenar la IA** con las fotos ciudadanas. | Ley 1581 de 2012 y viabilidad de la fase 5. | **[Q-14]**, DP-7. Inventario de datos y retenciones propuestas en `PRIVACY_COMPLIANCE.md`. Requiere revisión legal. |
| V10 | **Mapa base** (teselas): no está definido en ningún documento. MapLibre lo necesita. | Coste, términos de uso y disponibilidad. | ✅ Resuelto: ADR-0014 aceptado (DP-9). |
| V11 | **Búsqueda por dirección** (geocodificación) como alternativa al GPS. | Accesibilidad para adultos mayores. | El documento solo exige "corregir manualmente el punto". **[Q-16]**. |
| V12 | **Responsable del tratamiento de datos** y **operador de la plataforma** (Alcaldía, universidad, ONG o particular). | Legal, hosting y acceso a fuentes oficiales. | **[Q-6]** → iniciativa independiente; responsable legal pendiente (DP-5). |
| V13 | **Normalización de indicadores** por población y extensión: hace falta una fuente oficial de población por comuna y barrio. | Analítica. | Fase 7. Fuente por verificar. |
| V14 | **Formatos de foto.** Los iPhone generan HEIC. | El reporte puede fallar en iOS. | **[H]** El cliente convierte o comprime a JPEG antes de subir. El servidor acepta JPEG, PNG y WebP. Validar en dispositivos reales. |
| V15 | **Qué capa de barrio es la oficial.** La Alcaldía publica dos: el límite político-administrativo (servicio `VC_Limite_Politico_Admtivo`, actualizado en 2014) y el "límite barrio-vereda catastral", ajustado a predios y actualizado a diario. | Asignación territorial de los reportes. | **[Q-10]**. |

## 3. Requisitos confirmados (base para el diseño)

- Reporte sin registro, en 4 pasos, con código de consulta.
- Fotografía obligatoria (cámara o galería). Ubicación por GPS con consentimiento, o selección manual.
- Mapa con estados, alternativa en lista con la misma información y ficha con historial.
- Las validaciones ciudadanas son registros individuales y **nunca** cambian el estado por sí solas.
- La IA es una herramienta de asistencia: **nunca** confirma un punto ni declara una limpieza.
- La limpieza se verifica mediante un proceso explícito.
- Historial auditable de los cambios de estado y de las decisiones administrativas.
- Portal ciudadano y panel administrativo separados.
- WCAG 2.2 AA, mobile-first, PWA, tamaño de texto ajustable, sin depender solo del color.
- Territorio configurable y escalable: Tejelo → Medellín → Valle de Aburrá.
- Monolito modular hexagonal, con el motor de IA separado.

## 4. Preguntas priorizadas

### P0 — bloquean el inicio de la fase 2

| ID | Pregunta | Estado |
|---|---|---|
| **Q-1** | ¿Se aprueba separar **Reporte** y **Punto crítico** (ADR-0002)? | ✅ Aprobado (§0.1) |
| **Q-2** | ¿Cuál es la lista final de categorías? | ✅ Decidido (§0.1). Detalles en DP-1, DP-2 y DP-8. |
| **Q-3** | ¿Publicación inmediata en el mapa? | ✅ Aprobado con condiciones (§0.1) |
| **Q-5** | ¿Código abierto? ¿Con qué licencia? | ✅ Apache-2.0 (DP-3) y detectores RF-DETR / D-FINE (DP-4) |
| **Q-6** | ¿Responsable legal de los datos y presupuesto? | ✅ Responsable: persona natural promotora (DP-5). ⏸ Presupuesto aplazado hasta tener el proyecto en local (DP-6). |

### P1 — necesarias antes de la fase 3 o 4

| ID | Pregunta |
|---|---|
| ~~Q-4~~ | ✅ Decidido (§0.1): solo Tejelo. Durante el piloto, ¿se rechazan los reportes fuera de Tejelo o se aceptan en toda Medellín y solo se *promueve* Tejelo? |
| **Q-7** | ¿El MVP tendrá cuentas ciudadanas opcionales o solo validaciones anónimas? |
| **Q-8** | ¿Qué determina la **prioridad** de un reporte? ¿Es manual o calculada? ¿Con qué factores? |
| **Q-9** | ¿Es válido el mecanismo de "solicitar información" mediante el código del reporte (C7)? |
| **Q-10** | ¿Qué capa de barrio es la fuente de verdad: la político-administrativa o la catastral? |
| **Q-15** | ¿Qué precisión debe tener la ubicación pública? Por ejemplo, ¿redondear a ~50 m? **[H]** |

### P2 — pueden resolverse en fases posteriores

| ID | Pregunta |
|---|---|
| **Q-11** | ¿Qué canales de notificación se quieren y a quién van dirigidos (staff, organizaciones, ciudadanos con cuenta)? |
| **Q-12** | ¿Qué se espera exactamente del módulo Environmental (indicadores, capas, clasificación)? |
| **Q-13** | ¿Existe o se prevé un acuerdo con la Alcaldía, Emvarias, la JAC de Tejelo u organizaciones para registrar intervenciones? |
| **Q-14** | ¿Las fotos ciudadanas se podrán usar para entrenar la IA? ¿Cuánto tiempo se conservan las fotos originales? |
| **Q-16** | ¿Se necesita buscar por dirección, o basta con mover el marcador en el mapa? |

## 5. Riesgos técnicos

| Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|
| **Licencia AGPL de Ultralytics YOLO** incompatible con la licencia que se elija si no es AGPL. | Alta si se elige Apache-2.0 | Alto | Ultralytics queda excluido (Q-5). ADR-0007: RF-DETR Nano a Large (Apache-2.0 en código y pesos, verificado). |
| **Pesos preentrenados con datasets de términos restrictivos** (p. ej., Objects365). | Media | Medio | Usar solo checkpoints con licencia de pesos declarada. El README de D-FINE advierte que sus checkpoints Objects365 no están liberados para uso comercial. Registrar el origen de los pesos en la tarjeta del modelo. |
| **Responsabilidad legal personal** del promotor como persona natural (DP-5). | Confirmado | Alto | Ningún dato personal real (ni siquiera en pruebas) antes de la puerta G4: documentos legales revisados, minimización estricta y retenciones cortas. Más adelante se puede valorar trasladar la responsabilidad a una entidad (opciones B/C). |
| **Precios y disponibilidad de hosting barato volátiles en 2026** (subidas de Hetzner en abril y junio de 2026, reducción del nivel gratuito de Oracle). | Alta | Medio | ADR-0013: arquitectura portable con Docker Compose, sin servicios propietarios. Los precios se revisan el día en que se decida. |
| **Usuarios manipulando residuos peligrosos** por intentar fotografiarlos. | Media | Alto | Advertencia de seguridad obligatoria en la categoría especial (RN-27). La plataforma no es un canal de emergencias (RN-28). |
| **No hay dataset local**: los datasets públicos son europeos, de primer plano o aéreos. | Alta | Alto | IA en modo sombra. Recolección local con consentimiento. Métricas con un conjunto de prueba local antes de exponer resultados. |
| **MinIO** sin binarios ni imágenes oficiales para la edición comunitaria desde oct-2025. | Confirmado | Medio | ADR-0006: solo se usa la API S3 a través de un puerto. El proveedor se elige en un spike de la fase 2. |
| **Capa oficial de barrios desactualizada** (político-administrativa, 2014) o sin licencia explícita. | Media | Medio | Territorios versionados (`valid_from`/`valid_to`), registro de la fuente y su licencia, confirmación con la Alcaldía. |
| **Spam o reportes falsos** al permitir reportes anónimos. | Media | Medio | Límites de frecuencia, idempotencia, hash perceptual de imágenes, desafío *proof-of-work* accesible y moderación obligatoria. |
| **Exposición de datos personales** en las fotos: rostros, placas, viviendas. | Alta | Alto | Moderación previa a la publicación, recodificación sin EXIF y desenfoque (manual en el MVP, asistido después). |
| **Uso en exteriores con mala red** y móviles de gama baja. | Alta | Medio | Compresión en el cliente, borrador en IndexedDB, reintento manual y presupuesto de tamaño del bundle ciudadano. |
| **Términos de Google Earth Engine**: uso gubernamental u operativo exige cuenta comercial. | Media | Bajo | Earth Engine no es una dependencia del MVP. Se prefieren Copernicus y USGS (ver `EXTERNAL_SOURCES.md`). |
| **Expectativas sobre las imágenes satelitales**: 10-30 m/píxel no permiten ver basura en la calle. | — | Medio | Documentado. Uso limitado a contexto ambiental territorial. |
| **Interpretación errónea de indicadores**: más reportes no significa más contaminación. | Alta | Medio | Definición escrita de cada indicador y normalización por población o área. |
