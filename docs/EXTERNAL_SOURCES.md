# Fuentes externas, datasets y servicios — EcoVision Medellín

**Fecha de verificación:** 2026-11-17 · **Estado:** investigación de escritorio de la fase 1.

Reglas del documento:
- **Verificado**: consultado directamente en la fuente oficial durante esta fase.
- **Parcial**: hay evidencia oficial, pero falta algún dato (licencia, cuotas, frecuencia).
- **No verificado**: solo hay fuentes secundarias o no se encontró información. **No se debe integrar hasta confirmarlo.**
- Ninguna integración se considera funcional hasta tener una prueba automatizada contra la fuente real.

---

## 1. Límites territoriales (requisito crítico)

### 1.1 Alcaldía de Medellín — Servicio ArcGIS `VC_Limite_Politico_Admtivo` (GeoMedellín) — **Verificado (parcial en licencia)**

- **URL base:** `https://www.medellin.gov.co/servidormapas/rest/services/mapas_nacionales/VC_Limite_Politico_Admtivo/MapServer`
- **Capas consultadas:**
  - `0` Barrios y Veredas: campos `codigo`, `nombre`, `limitecomunacorregimientoid`, `subtipo_barriovereda`, `fecha_actualizacion`.
  - `1` Comunas y Corregimientos: campos `codigo`, `nombre`, `subtipo_comunacorregimiento`.
  - `2` Límite del Municipio de Medellín (capa de 2014).
- **Geometría:** polígonos en **EPSG:9377** (MAGNA-SIRGAS 2018 / Origen-Nacional). Hay que reproyectarlos a EPSG:4326 al importarlos.
- **Formatos de consulta:** JSON, GeoJSON y PBF. `maxRecordCount = 2000`, suficiente para los ~330 barrios y veredas, aunque conviene paginar igualmente.
- **Comprobación del piloto:** existe el registro `nombre = "Tejelo"`, `codigo = "0504"`, `limitecomunacorregimientoid = "05"`, con `fecha_actualizacion` = 2014-12-17. Confirma barrio Tejelo, comuna 5.
- **Limitaciones:** el servicio no declara licencia (`copyrightText` vacío o como marcador). Los datos de barrios tienen fecha de 2014. Hay que confirmar con la Alcaldía las condiciones de reutilización y la vigencia.
- **Integración probada (2026-11-17, T-2.9):**
  - El servidor rechaza con 403 el User-Agent por defecto de `curl`. Responde a un User-Agent honesto que identifica al proyecto. Nunca se suplanta un navegador.
  - `outSR=4326` con `f=geojson` devuelve las geometrías ya reproyectadas. No hace falta GDAL (ADR-0005).
  - Contenido: 1 municipio (código local `001`), 21 comunas y corregimientos con nombre más 2 áreas sin nombre (`SN01`, `SN02`), y 332 barrios y veredas (271 barrios, 61 veredas). No hay códigos duplicados ni nulos.
  - **Calidad:** la unión de los barrios coincide con el área del municipio (376,22 km²). Los 330 barrios con nombre caben dentro de su comuna (con tolerancia de 5 m). Los barrios "Sin Nombre" `SN01` y `SN02` se salen de su comuna un 16,5 % y un 44 % en la fuente. Se importan tal cual y se reporta a la Alcaldía junto con T-1.9.

### 1.2 GeoMedellín Open Data (ArcGIS Hub) — "Límite barrio vereda catastral" — **Parcial**

- Dataset publicado en el hub de datos abiertos de GeoMedellín. Según su descripción, el trazado se ajusta a predios y manzanas, y existe una capa derivada de comuna o corregimiento que se regenera a diario por disolución.
- **Diferencia con 1.1:** es el límite *catastral*, no el político-administrativo. Pueden no coincidir. Ver pregunta Q-10.
- **Pendiente:** verificar el formato de descarga, la licencia y la fecha efectiva.

### 1.3 MEData (portal de datos abiertos de Medellín) — **Parcial**

- Portal oficial de datos abiertos de la Alcaldía (~600 datasets según la propia Alcaldía).
- Al acceder al portal se aceptan su política de privacidad y sus condiciones de uso. **La licencia varía por dataset** y algunos espejos indican "no se facilita licencia".
- **No se encontraron** términos específicos de la API ni límites de uso.
- **Acción:** revisar la licencia dataset por dataset antes de usar cualquiera y documentarla en `geo.data_sources`.

### 1.4 DANE — Marco Geoestadístico Nacional (MGN) — **Parcial**

- División político-administrativa nacional (departamentos y municipios), basada en los límites oficiales del IGAC. Se descarga desde el Geoportal del DANE por vigencias.
- **Uso previsto:** límites de los 10 municipios del Valle de Aburrá en la expansión metropolitana.
- **Pendiente:** licencia o condiciones de reutilización (no encontradas) y vigencia más reciente.

### 1.5 Área Metropolitana del Valle de Aburrá (AMVA) — **No verificado**

- Existe una capa `Barrios_AMVA` dentro de un servicio de la Alcaldía (`CartografiaBase_BN_Seguridad`), pero no se verificaron su origen, cobertura ni licencia.
- **Acción:** contactar al AMVA o buscar su geoportal antes de la expansión metropolitana.

## 2. Imágenes satelitales y de observación de la Tierra

> **Restricción técnica:** Sentinel-2 (10 m/píxel en bandas visibles) y Landsat (30 m; 15 m pancromático) **no pueden** identificar bolsas de basura, muebles ni acumulaciones en una calle. Un píxel de Sentinel-2 cubre 100 m². Estas fuentes solo sirven para el **contexto ambiental territorial**: cobertura vegetal, cambios de uso del suelo y, como mucho, sitios de disposición de varios cientos de m², sin garantías.

### 2.1 Copernicus Sentinel-2 (Copernicus Data Space Ecosystem) — **Parcial**

- **Acceso:** gratuito con recursos limitados. Requiere autenticación para descargar.
- **APIs:** catálogo con 4 protocolos REST, entre ellos OData (descarga) y STAC (`https://stac.dataspace.copernicus.eu/v1`, colección `sentinel-2-l1c`, con la advertencia de que el modelo STAC "aún está evolucionando"). También está el Sentinel Hub Catalog API.
- **Licencia (revisada el 2026-11-17):** según el *Sentinel Data Legal Notice* de la ESA, basado en el Reglamento (UE) 377/2014 y el Reglamento Delegado (UE) 1159/2013, el acceso es **libre, completo y abierto**, sin garantías. Se permite reproducir, distribuir, comunicar al público, adaptar y modificar, siempre que el uso sea lícito. **Atribución obligatoria:** "Copernicus Sentinel data [año]" para datos sin modificar y "Contains modified Copernicus Sentinel data [año]" para datos adaptados. Quien distribuya los datos debe informar de su origen con ese aviso. Es compatible con la apertura del proyecto. *Fuente: fragmentos del PDF oficial de la ESA. Antes de la fase 6 hay que releer el PDF completo para la redacción exacta.*
- **Pendiente:** cuotas exactas para usuarios gratuitos.

### 2.2 Landsat Collection 2 (USGS) — **Verificado**

- Datos de **dominio público**. No requieren permiso, pero se pide citar al USGS como fuente. La política de datos abiertos sin coste está vigente desde 2008.
- **Acceso:** EarthExplorer, **M2M API** (REST/JSON) y acceso en la nube comercial (la nube puede generar costes propios).
- **Pendiente:** requisitos de inicio de sesión del M2M.

### 2.3 Google Earth Engine — **Verificado (condiciones)**

- Niveles no comerciales (Community, Contributor y Partner) con cuotas mensuales de cómputo. Community: 150 EECU-horas al mes para proyectos no comerciales verificados.
- **Los proyectos no comerciales deben verificar periódicamente su elegibilidad.**
- **Las agencias gubernamentales** y el uso operativo requieren una **cuenta comercial**. Universidades y ONG pueden usarlo gratis para investigación no comercial.
- **Implicación:** el tipo de licencia depende del operador de la plataforma (Q-6). **No se recomienda como dependencia del producto.** Como mucho, para análisis exploratorio.

### 2.4 Banco de imágenes de la Alcaldía de Medellín (ortofotos) — **No verificado**

- La Alcaldía publica documentos de términos ("Licencia Abierta", "Semilibre", "Privativa") para su banco de imágenes: ortofotos e imágenes satelitales.
- Las ortofotos de alta resolución podrían ser **mucho más útiles** que Sentinel o Landsat para el contexto urbano. Hay que verificar la resolución, la fecha, la cobertura de Castilla y qué licencia aplica a cada producto.

## 3. Datasets para visión artificial

> Ningún dataset encontrado es de contexto urbano colombiano. Todo modelo preentrenado deberá evaluarse con un **conjunto de prueba local** antes de exponer resultados.

| Dataset | Contenido | Licencia | Estado | Relevancia |
|---|---|---|---|---|
| **TACO** (Trash Annotations in Context) | ~1.500 imágenes, 60 categorías de residuos "in the wild", sobre todo objetos sueltos en primer plano | Fuentes secundarias: **CC BY 4.0** (dataset) y **MIT** (código) | Parcial: falta confirmarla en la fuente oficial | Media: objetos individuales, no acumulaciones |
| **GIGO** (Ámsterdam) | ~25k imágenes a nivel de calle: basura, bolsas, voluminosos, cartón | No encontrada | No verificado | Alta en contenido (incluye voluminosos), pero contexto europeo |
| **StreetView-Waste** (WACV 2026) | 36.478 imágenes ojo de pez desde camiones recolectores | Los autores anuncian publicación; licencia no encontrada | No verificado | Media: cámara y perspectiva distintas a un móvil |
| **MDWD** (arXiv 2608.00257) | Residuos sólidos municipales a nivel de calle en entornos urbanos densos | No revisada | No verificado | Potencialmente alta: revisar |
| **DroneWaste** | ~5k imágenes aéreas de botaderos ilegales (ortomosaicos de dron) | Reportada como CC BY 4.0 | No verificado | Baja para fotos de móvil; útil si en el futuro se usan drones |
| **Littering (Roboflow Universe)** | Acciones de arrojar basura | CC BY 4.0 (según la página) | Parcial | Baja: detecta acciones, no acumulaciones, e implica vigilancia de personas (fuera de alcance por privacidad) |

**Estrategia propuesta:**
1. Línea base con un detector preentrenado y ajustado con los datasets que tengan licencia verificada compatible.
2. Dataset local construido con fotos del piloto, con **consentimiento explícito** en los términos de uso, anonimización previa (rostros y placas) y etiquetado en una herramienta autohospedada (candidata: CVAT, por verificar).
3. Conjunto de prueba local separado y congelado, con métricas mAP, precisión y recall por clase, publicadas en cada versión del modelo.

## 4. Modelos de detección (licencias)

Verificación del 2026-11-17: licencia del código consultada en la API de GitHub; licencia de los pesos según el README oficial de cada repositorio.

| Opción | Código | Pesos | Estado |
|---|---|---|---|
| **Ultralytics YOLO** | AGPL-3.0 | AGPL-3.0, extendida a los modelos entrenados. Licencia Enterprise de pago. | **Verificado.** Excluido (Q-5). |
| **RF-DETR** (`roboflow/rf-detr`) | Apache-2.0 | **Nano, Small, Medium, Large: Apache-2.0.** Atto, Femto, Pico, XL y 2XL: PML 1.0 (en el extra `rfdetr[plus]`). | **Verificado** (README §License). Resuelve la contradicción entre fuentes secundarias. |
| **D-FINE** (`Peterande/D-FINE`) | Apache-2.0 | Su README advierte que los checkpoints Objects365 no deben considerarse liberados para uso comercial | **Verificado** |
| **RT-DETR** (`lyuwenyu/RT-DETR`) | Apache-2.0 | Revisado el 2026-11-17: sin licencia separada para los pesos. Muchos checkpoints están "convertidos desde Paddle" (PaddleDetection). Hay variantes solo COCO y variantes "COCO + Objects365" (preentrenadas con Objects365, con el mismo riesgo que D-FINE). | Código verificado. Pesos: sin declaración explícita. No es candidato (DP-4). |
| **YOLOX** (`Megvii-BaseDetection/YOLOX`) | Apache-2.0 | Revisado el 2026-11-17: pesos COCO publicados en GitHub Releases, sin licencia separada. Por defecto aplicaría la del repositorio, pero no está declarado. | Código verificado. Pesos: sin declaración explícita. No es candidato (DP-4). Poca actividad (último push en 2025-06). |
| **torchvision** (`pytorch/vision`) | BSD-3-Clause | Términos propios por modelo | Código verificado. Pesos por aclarar. |
| **OpenCV** | Apache-2.0 | — | Verificado |

Decisión en ADR-0007 (rev. 2): candidato principal RF-DETR Nano a Large (pendiente de aprobación, DP-4).

## 5. Mapa base (teselas) — **Evaluado el 2026-11-17 (T-1.6)** → ADR-0014

| Opción | Hallazgo | Estado | Veredicto |
|---|---|---|---|
| **Teselas ráster de openstreetmap.org** | La política oficial prohíbe el uso intensivo o inapropiado y permite bloquear sin aviso. No hay SLA. | Verificado (OSMF) | ❌ No apto para producción |
| **Teselas vectoriales de la OSMF** (`vector.openstreetmap.org`, esquema Shortbread) | "Best effort", sin SLA ni garantías. Capacidad estrictamente limitada; los servicios comerciales o que buscan donaciones tienen más riesgo de perder el acceso. Prohíbe la descarga masiva. Exige atribución, User-Agent y Referer válidos. | Verificado (política oficial) | ❌ No apto como dependencia del producto |
| **OpenFreeMap** (instancia pública) | Gratis, sin claves, sin registro ni cookies, y según su documentación sin límites de vistas. Los términos (feb-2025) lo ofrecen "as-is", sin garantías, y el servicio puede cambiar o terminar. Se financia con donaciones. | Verificado (documentación y ToS) | 🟡 Válido para desarrollo y como respaldo |
| **Protomaps / PMTiles autoalojado** | Descarga gratuita del planeta y extracción de una región con el CLI `pmtiles extract`. Código BSD-3. Las teselas son una *Produced Work* de OSM bajo **ODbL** (atribución obligatoria). El formato PMTiles se sirve como un archivo estático mediante peticiones HTTP *range*. | Verificado (documentación de Protomaps) | ✅ **Adoptado** (ADR-0014, DP-9) |
| **Fuentes y sprites del mapa (protomaps/basemaps-assets)** | Fuentes Noto Sans (Regular, Medium, Italic) en glifos PBF y sprites `light` v4, copiados en `frontend/citizen-web/public/map-assets` y servidos desde el mismo origen. Fuentes: **SIL OFL 1.1**; sprites: derivados de tangrams/icons, **MIT** (licencias incluidas junto a los archivos). | Verificado (README y licencias del repositorio, 2026-11-18) | ✅ **Adoptado** |
| **Tipografía Work Sans (Fontsource)** | Variable (eje de peso), subconjunto latino en woff2 (`@fontsource-variable/work-sans` 5.3.0, 50 KB), alojada con cada aplicación: `frontend/citizen-web/public/fonts` y `frontend/admin-web/assets`, con su licencia. Sustituye a Fraunces y Atkinson Hyperlegible (UX_UI_DESIGN §13). **SIL OFL 1.1.** | Verificado (paquete en jsDelivr y LICENSE, 2026-11-21) | ✅ **Adoptado** |
| **Foto «CASTILLA, MEDELLIN - panoramio.jpg» (Wikimedia Commons)** | José David Román Ramírez. **CC BY 3.0**: atribución en la página y en `public/photos/CREDITS.md`; reducida, recomprimida y sin metadatos. | Verificado (página del archivo en Commons, 2026-11-18) | ✅ **Adoptado** |
| **Cartografía base de la Alcaldía** (`MAP5_Cartobase`, ArcGIS ráster) | Licencia no declarada | No verificado | Capa opcional en el futuro, si se confirma la licencia |
| **Proveedor comercial con plan gratuito** | Requiere clave y tiene límites. Es un encargado más que recibe datos de navegación. | — | No necesario |

**Privacidad:** con un servicio de teselas de terceros, cada visita al mapa envía a ese tercero la IP del ciudadano y la zona que mira. Autoalojar el mapa base evita un encargado más del tratamiento (PRIVACY_COMPLIANCE §3).

## 6. Otras fuentes relevantes

| Fuente | Interés | Estado |
|---|---|---|
| **Emvarias / Secretaría de Medio Ambiente** — puntos críticos oficiales | La Alcaldía y Emvarias publican cifras de puntos críticos intervenidos y "graduados". El PGIRS 2024-2027 tiene una sección "Puntos críticos". | **No se encontró un dataset abierto.** Existen cifras en informes y noticias, con valores que varían según fuente y fecha. Posible alianza (Q-13). |
| **datos.gov.co** (portal nacional) | Datasets de residuos o de Antioquia | No revisado |
| **Población por comuna y barrio** | Normalización de indicadores | Fuente oficial por identificar (fase 7) |
| **Línea 123 de Medellín** (Número Único de Seguridad y Emergencias, operado por el SIES-M) | Aviso de emergencia en la categoría especial (RN-28) | **Verificado** en páginas oficiales de la Alcaldía (T-1.16) |
| **Línea 123, módulo ambiental** (Secretaría de Medio Ambiente) | Atiende animales heridos, lesionados, atropellados o maltratados (RN-32) | **Verificado** (noticia oficial de la Alcaldía, 2022; Telemedellín, 2025) |
| **Recolección de animales muertos en vía pública** | Canal al que orienta la pantalla de RN-32 | **No verificado.** Fuentes secundarias citan la "Línea Amiga Emvarias" (604 444 56 36), pero no aparece en ninguna página oficial consultada. Hay que confirmarlo directamente con Emvarias (T-1.19). |

## 7. Almacenamiento de objetos

| Opción | Estado | Nota |
|---|---|---|
| **MinIO Community** | **Verificado: no recomendado.** Desde oct-2025 solo se distribuye como código fuente (sin binarios ni imágenes Docker oficiales). La consola de administración se eliminó en mayo de 2025. Fuentes de 2026 indican modo de mantenimiento o repositorio archivado. | ADR-0006 |
| **SeaweedFS** | **Verificado y adoptado** (2026-11-17): Apache-2.0, release 4.54 (2026-11-16), imagen oficial `chrislusf/seaweedfs` actualizada a diario | ADR-0006 |
| RustFS / Garage / VersityGW | Verificados como alternativas: RustFS Apache-2.0 (1.0.6), Garage AGPL-3.0 (servidor externo, no se enlaza), VersityGW Apache-2.0 | Respaldo si SeaweedFS falla |
| S3 gestionado (AWS, GCP con interoperabilidad, etc.) | — | Depende del hosting (Q-6). |
| **Cloudflare R2** | Parcial: la documentación oficial indica 10 GB-mes de almacenamiento y 1M de operaciones clase A y 10M de clase B gratis al mes, recurrentes, y salida gratis | Faltan por verificar el requisito de medio de pago y el comportamiento al superar el nivel gratuito |

## 8. Hosting (Q-6, ADR-0013) — sin contratar nada

| Opción | Hallazgo | Estado |
|---|---|---|
| **AWS Free Plan** | Cuentas nuevas desde el 15-jul-2025: hasta US$200 en créditos, 6 meses. Las cuentas del plan gratuito no generan cargos hasta pasar a plan de pago. | Verificado (anuncio oficial de AWS). Detalles tras la expiración solo en fuentes secundarias. |
| **Oracle Cloud Always Free** | Fuentes secundarias de 2026 indican una reducción de la asignación ARM, deshabilitación de instancias que exceden el límite y frecuentes errores de "sin capacidad". La página oficial incluye una sección de reclamación de instancias inactivas. | Parcial. Fechas y cifras contradictorias. |
| **VPS de bajo coste** (Hetzner, OVH, Contabo, etc.) | Subidas de precio en 2026: Hetzner en abril y en junio, con los planes económicos a veces no disponibles para pedidos nuevos; OVH en marzo. Los rastreadores dan precios contradictorios. | No verificado en las páginas oficiales. **Revisar el día de la decisión.** |

## 9. Licencias de modelos y fuentes: control continuo

Cada dependencia, dataset y peso que se integre se registra con su licencia y su fuente. CI incluye un control de licencias de dependencias (ADR-0007, ADR-0012).

## Referencias consultadas

- Servicio REST Alcaldía: https://www.medellin.gov.co/servidormapas/rest/services/mapas_nacionales/VC_Limite_Politico_Admtivo/MapServer
- Límite barrio vereda catastral (espejo con descripción): https://hub.tumidata.org/dataset/af9ed3e4-91a8-d9cf-6567-92418106d943
- MEData (Alcaldía): https://www.medellin.gov.co/es/transparencia/medata/
- Términos banco de imágenes: https://www.medellin.gov.co/servicios/metadatos_gis/BancoImagenes/Terminos/Abierta.pdf
- DANE MGN: https://geoportal.dane.gov.co/servicios/descarga-y-metadatos/datos-geoestadisticos/?cod=112
- Sentinel Data Legal Notice (ESA): https://sentinel.esa.int/documents/247904/690755/Sentinel_Data_Legal_Notice
- Copernicus OData: https://documentation.dataspace.copernicus.eu/APIs/OData.html · STAC: https://documentation.dataspace.copernicus.eu/APIs/STAC.html
- Landsat public domain: https://usgs.gov/faqs/are-landsat-data-cloud-still-considered-be-within-public-domain · Acceso: https://www.usgs.gov/landsat-missions/landsat-data-access
- Earth Engine tiers: https://developers.google.com/earth-engine/guides/noncommercial_tiers
- Ultralytics license: https://www.ultralytics.com/license
- RF-DETR license: https://roboflow.com/model-licenses/rf-detr
- TACO: https://arxiv.org/abs/2003.06975
- Revisión de datasets de residuos: https://github.com/AgaMiko/waste-datasets-review
- StreetView-Waste: https://arxiv.org/abs/2511.16440v1
- MDWD: https://arxiv.org/pdf/2608.00257
- MinIO (cambio de distribución): https://linuxiac.com/minio-with-yet-another-controversial-move/ · https://linuxiac.com/minio-ends-active-development/
- PGIRS 2024-2027: https://medellin.gov.co/es/wp-content/uploads/2025/02/ACTUALIZACION-PGIRS-2024-2027.pdf
- RF-DETR (licencias por tamaño): https://github.com/roboflow/rf-detr · D-FINE: https://github.com/Peterande/D-FINE · RT-DETR: https://github.com/lyuwenyu/RT-DETR
- AWS Free Tier (jul-2025): https://aws.amazon.com/about-aws/whats-new/2025/07/aws-free-tier-credits-month-free-plan
- Oracle Always Free: https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm · reducción 2026: https://infoq.com/news/2026/07/oracle-cloud-free-tier-limits/
- Hetzner 2026: https://www.tomshardware.com/tech-industry/hetzner-to-raise-prices-by-up-to-37-percent-from-april-1 · https://www.bitdoze.com/hetzner-cloud-cost-optimized-plans/
- Cloudflare R2 pricing: https://developers.cloudflare.com/r2/pricing/
- Política de teselas OSMF: https://operations.osmfoundation.org/policies/tiles/ · teselas vectoriales: https://operations.osmfoundation.org/policies/vector/
- OpenFreeMap: https://openfreemap.org · ToS: https://openfreemap.org/tos/
- Protomaps (descargas y extracción): https://docs.protomaps.com/basemaps/downloads · PMTiles: https://docs.protomaps.com/pmtiles/
- Línea 123 Medellín: https://www.medellin.gov.co/es/sala-de-prensa/noticias/el-123-una-linea-que-salva-vidas-en-medellin/ · módulo ambiental: https://www.medellin.gov.co/es/?p=100972 · Telemedellín: https://telemedellin.tv/rutas-medellin-proteccion-de-los-animales/760619/
- Residuo sólido especial (concepto SSPD): https://ambitojuridico.com/sites/default/files/2022-11/Cpto-594SS-22.pdf · Resolución 1257/2021: https://normas.cra.gov.co/gestor/docs/resolucion_minambienteds_1257_2021.htm
