# The Prompts Factory: investigación de ejemplos y prompts

> Fecha: 2026-11-25. Fuente: https://thepromptsfactory.com (biblioteca «Web Animations», 111 estudios).
> Complementa y profundiza `docs/MOTION_RESEARCH.md` (2026-11-23). No modifica el producto.

## 0. Método, acceso y límites

**Cómo se exploró.** Con el navegador integrado, desde la interfaz pública del sitio:

1. Se rechazaron las cookies opcionales.
2. Se recorrió el catálogo con el buscador del propio sitio y se reunieron los 111 títulos.
3. Se abrió individualmente el modal de cada estudio seleccionado (32).
4. De cada modal se anotó su ficha: subtítulo, tecnología declarada, inspiración declarada y duración del vídeo.
5. En 14 estudios se pausó el vídeo de la vista previa y se revisaron fotogramas en instantes concretos, dentro
   de la misma página (sin descargar archivos), para medir cuándo empieza y termina cada movimiento.

**Enlaces.** El sitio no tiene una URL por estudio: todos se abren en un modal sobre la portada. La referencia
verificable de cada uno es *portada → buscador → título exacto*, más el nombre del vídeo de la vista previa,
que se indica en la matriz.

**Prompts.**

- El modal no muestra el prompt. Solo puede **copiarse** con cuenta, y el plan gratuito permite 3 copias al mes.
- Las 3 copias de noviembre se usaron el 2026-11-23, con la sesión del responsable, en **STRATA (Organic
  dissolve), ATLAS y CHAPTER**. Su análisis está en §3 y procede de las notas de lectura de ese día
  (`MOTION_RESEARCH.md` §4). El texto original no se conserva en el repositorio: los términos del sitio
  prohíben redistribuirlo.
- El 2026-11-25 se comprobó sin sesión que «Copy prompt» abre el registro con ese mismo límite. El responsable
  decidió no gastar más copias y seguir con lo accesible.
- Los demás estudios se marcan con: **«Prompt no accesible — análisis basado únicamente en la vista previa»**.

**Qué no se hizo.** No se usó scraping ni se intentó saltar el límite de copias. Tampoco se descargaron vídeos
ni imágenes del sitio, y no se usa ninguna de sus imágenes en los prototipos.

**Precisión de los tiempos.** Las duraciones de este documento son **medidas en fotogramas** y aproximadas
(±0,1–0,2 s). Los únicos valores exactos (curvas, ventanas de fase, fps) son los de los tres prompts leídos.

## 1. Catálogo

Los 111 estudios cubren texto, botones, galerías, transiciones de página, carruseles de producto y escenas 3D.

- Unos 40 son carruseles o escenas de producto con Three.js o WebGL: latas, joyas, coches, prendas.
- Casi la mitad declara una «inspiración» en sitios premiados. Según los términos del sitio, esa mención **no
  concede permiso de uso** sobre marcas ni recursos.
- Matices de nombre:
  - ORBIT aparece como «Looping button animation».
  - BLOOM aparece como «BLOOM chromatic grid animation».
  - STRATA tiene dos estudios: «STRATA transition» (Organic dissolve, el pedido) y «Perspective image stack».
  - CHAPTER también tiene dos: «Story sequence» (el pedido) y «Card entrance».

## 2. Los 12 ejemplos prioritarios

### 2.1 Tipografía

#### MANIFESTO — Line wipe
- **Ficha:** JavaScript y CSS; inspirado en Lando Norris; vídeo `manifesto-wipe.mp4`, de 14 s.
- **Prompt:** no accesible — análisis basado únicamente en la vista previa.
- **Observado:**
  - Al cargar, bloques de color coral barren cada línea de un titular de cuatro líneas, de izquierda a derecha y
    en cascada.
  - Cada bloque crece hasta cubrir la línea y se retira hacia la derecha, dejando el texto a la vista. Hay una
    línea fina vertical, como un cursor, en el borde del barrido.
  - La secuencia completa dura **≈1,2 s** (de 0,2 a 1,4 s). Después queda estática y el vídeo vuelve a empezar.
- **Diseño:**
  - Fondo crema y texto azul.
  - Mezcla, dentro de la misma frase, una sans y una serif itálica para las palabras de énfasis («Breaking»,
    «bold», «Every day»).
- **Lectura para EcoVision:** sirve para el titular del hero, una sola vez y sin bucle. Para el énfasis no hay
  serif con licencia en el proyecto, así que se sustituye por contraste de peso de Work Sans.

#### WEEKENDER — Rolling titles
- **Ficha:** JavaScript y CSS; `weekender-hover.mp4`, de 14 s.
- **Prompt:** no accesible — análisis basado únicamente en la vista previa.
- **Observado (fotograma a fotograma):** tres tarjetas verticales azul petróleo, cada una con foto y un pie con
  título en mayúsculas condensadas y una flecha. Al pasar el cursor:
  1. El fondo del pie y del marco pasa de petróleo a salmón en **≈0,3 s** (de 1,05 a 1,35 s).
  2. La flecha sale por la derecha y vuelve a entrar por la izquierda: un bucle corto.
  3. El título cambia a tinta oscura y empieza a desplazarse en horizontal como una cinta continua, recortada
     dentro del pie (a los 2,5 s se lee «…TAY»).
  4. Al salir, todo vuelve al estado inicial.
- **Lectura:**
  - El cambio de color del bloque es una señal de estado clara y barata.
  - La cinta continua perjudica la lectura: el texto nunca está entero.

#### FOCAL — Selective type focus
- **Ficha:** JavaScript y CSS; inspirado en Butter; `focal-type.mp4`, de 14 s.
- **Prompt:** no accesible — análisis basado únicamente en la vista previa.
- **Observado:**
  - Un párrafo grande con desenfoque progresivo fuera de una franja diagonal nítida.
  - Abajo a la derecha, un conmutador «Focus / Clear». Abajo a la izquierda, «Replay» y «Pause».
- **Lectura:**
  - Desenfocar texto impide leerlo a personas con baja visión.
  - Lo que sí vale como patrón es el conmutador que deja ver el texto completo y los controles de reproducción
    visibles, que respetan WCAG 2.2.2.

### 2.2 Botones e interacciones

#### ORBIT — Looping button
- **Ficha:** JavaScript y CSS; inspirado en Vibe; `orbit-button.mp4`, de 14 s.
- **Prompt:** no accesible — análisis basado únicamente en la vista previa.
- **Observado:**
  - El botón tiene la forma irregular de una mancha de pincel, verde oscuro, con el texto «JOIN THE CLUB ↗».
  - Al pasar el cursor, el texto se convierte en una cinta continua separada por asteriscos y la flecha
    desaparece. Al salir, la cinta se detiene y vuelve el texto con la flecha.
  - El titular mezcla una sans condensada con una serif itálica. Al fondo hay un dibujo de líneas (un balón).
- **Lectura:**
  - La forma orgánica del botón es memorable.
  - La cinta tiene el mismo problema que WEEKENDER: un botón de acción tiene que leerse siempre entero.

#### TABLE — Expanding aperture
- **Ficha:** JavaScript y CSS; inspirado en A24 (Ravi Klaassens); `table-aperture.mp4`, de 12 s.
- **Prompt:** no accesible — análisis basado únicamente en la vista previa.
- **Observado:** pantalla partida, con un panel granate a la izquierda (marca, titular serif de dos líneas y un
  enlace de texto «Take a seat ↗») y una foto a la derecha.
  1. **Hover (≈1,3–1,5 s):** el enlace de texto crece hasta convertirse en una píldora clara rellena. El
     enlace se vuelve botón.
  2. **Clic (≈1,7–2,1 s, unos 0,4 s):** la píldora se expande como una apertura rectangular semitransparente que
     cubre el panel y llega al marco completo.
  3. **Estado final:** foto a sangre con un titular nuevo («An evening well spent.») y controles pequeños abajo a
     la derecha. La secuencia vuelve al estado inicial.
- **Lectura:** es el mejor patrón del catálogo para EcoVision. Tiene tres estados legibles (enlace, botón y
  vista) y el elemento pulsado es el que se transforma en el destino: hay continuidad espacial.

#### KINETIC — Product disclosure
- **Ficha:** JavaScript y CSS; inspirado en Aardvark Book Club; `oc-answer-spring.mp4`, de 12 s.
- **Prompt:** no accesible — análisis basado únicamente en la vista previa.
- **Observado:**
  - Titular en mayúsculas, una foto de producto y tres filas de acordeón con fondo tintado e icono +/−.
  - Las respuestas se abren con un resorte breve.
  - Pueden quedar varias filas abiertas a la vez.
- **Lectura:** es un patrón de bajo riesgo y alta utilidad (ayuda, filtros, «Antes de empezar»). EcoVision ya lo
  usa en los filtros del mapa en móvil.

### 2.3 Fotografía y composición

#### ATLAS — Mosaic reveal
- **Ficha:** JavaScript y CSS; inspirado en SWSH; `atlas-mosaic.mp4`, de 18 s.
- **Prompt:** ✅ leído el 2026-11-23 (§3.2).
- **Observado:**
  - Con el scroll, fragmentos de foto salen hacia las esquinas y la frase se separa.
  - Una foto central crece hasta formar un mosaico a pantalla completa.
  - El proceso es reversible.
- **Lectura:**
  - Necesita entre 6 y 9 fotos con licencia. Hoy el proyecto tiene una (Castilla, CC BY 3.0).
  - Se queda como dirección para cuando haya fotos del piloto con consentimiento.

#### FIELD NOTES — Flying images
- **Ficha:** JavaScript y CSS; `field-notes-flight.mp4`, de 14 s.
- **Prompt:** no accesible — análisis basado únicamente en la vista previa.
- **Observado:** fotos que brotan del cursor, crecen sobre un paisaje y vuelven a su sitio.
- **Lectura:** es decorativo y solo funciona con ratón. Lo aprovechable es la idea de **cuaderno de campo**:
  fotos con anotaciones a mano, fecha y lugar, que se traslada a la galería sin animación ligada al cursor.

#### BLOOM — Color reveal
- **Ficha:** SVG, JavaScript y CSS; `chromatic-grid.mp4`, de 14 s.
- **Prompt:** no accesible — análisis basado únicamente en la vista previa.
- **Observado:**
  - Tres paneles verticales en blanco y negro.
  - El panel bajo el cursor recupera el color en unos 0,3 s y los demás vuelven al gris.
  - Un titular en lima (sans más itálica) atraviesa los tres paneles.
- **Lectura:**
  - Convertir a gris altera la imagen. **No se aplica a fotos de evidencia** de reportes.
  - Solo valdría para fotos editoriales del barrio, y siempre con el color visible por defecto en táctil y con
    movimiento reducido.

### 2.4 Navegación y transiciones

#### CHAPTER — Story sequence
- **Ficha:** JavaScript y CSS; inspirado en Pensatori Irrazionali; `pi-stories.mp4`, de 24 s.
- **Prompt:** ✅ leído (§3.3).
- **Observado:** historias con barras segmentadas, avance por tiempo, toque a izquierda o derecha y un
  reproductor.
- **Estado en EcoVision:** ya está aplicado a «¿Y después qué pasa?» (`UX_UI_DESIGN.md` §15).

#### STRATA — Organic dissolve
- **Ficha:** JavaScript y CSS; inspirado en A24 (Ravi Klaassens); `strata-dissolve.mp4`, de 16 s.
- **Prompt:** ✅ leído (§3.1).
- **Observado:** un panel de papel con texto se disuelve con borde orgánico al hacer scroll y descubre una foto.
  Es reversible.
- **Estado en EcoVision:** ya está aplicado a la portada (`src/dissolve.ts`, `UX_UI_DESIGN.md` §14).

#### MERIDIAN — Rotating atlas
- **Ficha:** Three.js, JavaScript y CSS; inspirado en No Art; `meridian-rotating-atlas.mp4`, de 12 s.
- **Prompt:** no accesible — análisis basado únicamente en la vista previa.
- **Observado:** un globo 3D que se arrastra, con etiquetas de lugares.
- **Lectura:**
  - La escala es global y el peso es alto (Three.js).
  - El barrio ya tiene MapLibre.
  - Lo aprovechable es tratar las etiquetas como tipografía editorial sobre el mapa.

## 3. Análisis de los tres prompts leídos

Los tres comparten una **arquitectura en dos capas**:

- **Preámbulo de integración, común a los tres:**
  - inspeccionar el proyecto;
  - distinguir entre un proyecto vacío y un producto existente;
  - pedir una única confirmación antes de tocar un producto;
  - conservar su marca y su contenido;
  - no importar adornos de la demo.

  Cierra con un «contrato de movimiento» que dice qué manda en caso de conflicto.
- **Especificación del efecto:** mecanismo, fórmulas, móvil, movimiento reducido, controles, rendimiento y
  matriz de verificación.

### 3.1 STRATA — Organic dissolve

| Aspecto | Cómo lo resuelve el prompt |
|---|---|
| Objetivo visual | Un papel que se disuelve con borde vivo y descubre la foto; se nombra lo que **no** es: ni onda SVG falsa, ni shader, ni fluido |
| Composición | Escena fija (sticky) de 100 svh dentro de un recorrido de 250 svh; la foto debajo y el papel encima |
| Movimiento | Umbral que depende del progreso del scroll (0–1), deformado por la velocidad y por una «fase de vida» que hace respirar el borde |
| Estados extremos | Forzados: papel entero en 0, papel ausente en 1 |
| Interacción | Ondas con un puntero fino según su velocidad vertical; el tacto se ignora para no romper el scroll nativo |
| Técnica | Ruido con semilla en dos octavas → campo → marching squares con casos ambiguos resueltos → curvas cuadráticas → `clip-path: path(evenodd)` |
| Rendimiento | Bucle a 30 fps que se detiene fuera de pantalla, con la pestaña oculta, con un modal abierto, en pausa o con movimiento reducido; arreglos tipados reutilizados |
| Accesibilidad | Botones de Pausa y Repetir con `aria-pressed`; corte instantáneo con movimiento reducido; barrido recto si falta `path()` |
| Verificación | 1440×1000, 390×844 y 820×1180, en ambos sentidos y con tacto real |

### 3.2 ATLAS — Mosaic reveal

| Aspecto | Cómo lo resuelve el prompt |
|---|---|
| Objetivo | Coreografía de una portada que se transforma en mosaico con el scroll |
| Movimiento | Cada elemento tiene su **ventana de progreso** dentro de un recorrido de unas 3,25 pantallas: la marca sale en una, el titular en otra, las palabras se separan en una tercera y el mosaico pasa de `inset 50%` a 0 mientras escala de 90/49 a 1 |
| Adaptación declarada | Sustituye los resortes de Framer Motion por un suavizado exponencial y avisa de que no son trayectorias idénticas; pide no afirmar paridad píxel a píxel |
| Móvil | Por debajo de 64 rem el original omite el mosaico; el prompt mantiene una portada en una pantalla con un botón para lanzarlo |
| Controles | Saltar, Pausa/Reproducir y Repetir, fuera de la imagen; con movimiento reducido, mosaico terminado |
| Integración | Controlador con estado explícito, función de render, espera a decodificar las imágenes y limpieza al desmontar |

### 3.3 CHAPTER — Story sequence

| Aspecto | Cómo lo resuelve el prompt |
|---|---|
| Composición | Geometría en porcentajes de la sección, con tres variantes (normal, ancha y teléfono), y colores en hexadecimal |
| Estado | Índice derivado del tiempo **activo** (sin contar pausas) en bloques de 5.000 ms; barras pasadas llenas, la actual llenándose y las futuras vacías |
| Interacción | Mitad izquierda o derecha y flechas para navegar; mantener pulsado más de 150 ms pausa; pulsación corta navega; se evita la doble navegación por el clic sintético |
| Restricción | Cambio de imagen directo, sin máscara ni fundido inventados |
| Reproductor | Controles que se ocultan a los 3 s pero siguen disponibles con el foco; Escape cierra |
| Requisitos | Controles de al menos 16 px y áreas táctiles de 44 px; un solo reloj que tiene en cuenta la visibilidad; limpieza al desmontar |

### 3.4 Calidad del resultado

Evaluación de los tres estudios con prompt leído:

| | STRATA | ATLAS | CHAPTER |
|---|---|---|---|
| Originalidad | Alta | Media | Media |
| Calidad visual | Alta | Alta | Media |
| Fluidez | Alta, aunque con CPU a 30 fps | Alta | Alta |
| Claridad de interacción | Alta (es scroll) | Alta | Alta |
| Complejidad | Alta (algoritmo) | Media | Media |
| Accesibilidad (tal como la pide el prompt) | Buena | Buena | Buena |
| Rendimiento | Medio | Medio | Alto |
| Reutilización en EcoVision | Ya aplicado | Bloqueado por falta de fotos | Ya aplicado |

**Por qué consiguen un resultado concreto y no genérico:** ver `PROMPT_ENGINEERING_PATTERNS.md`.

## 4. Candidatos adicionales (8)

Elegidos por su encaje con un servicio editorial, cartográfico y de participación. Ninguno tiene el prompt
accesible: el análisis se basa únicamente en la vista previa.

| Estudio | Ficha | Observado | Idea para EcoVision |
|---|---|---|---|
| **HELLO — Turning questions** | JavaScript y CSS; inspirado en Pensatori Irrazionali; `pi-contact.mp4`, 34 s | Formulario conversacional: una pregunta grande por pantalla, opciones en fichas, «Back», contador de paso y «Next». El texto de la pregunta entra letra a letra (a los 19,1 s, «Tell us more» aparece a medias) | **Reportar** como conversación: «¿Qué encontraste?», «¿Dónde está?». Encaja con el tuteo vigente |
| **ALPINE — Trail typography** | SVG, JavaScript y CSS; inspirado en Aardvark Book Club; `oc-curve-scroll.mp4`, 14 s | Una frase que recorre una curva SVG (`textPath`) sobre una foto de montaña, y su desplazamiento avanza con el scroll | **Firma cartográfica:** una frase que corre por el trazo de la quebrada o de la calle |
| **NOCTURNE — Expanding menu** | JavaScript y CSS; inspirado en Pensatori Irrazionali; `pi-menu.mp4`, 16 s | Un botón cuadrado en la esquina se expande en menos de 0,3 s en un panel crema que crece desde esa esquina, y el fondo se oscurece. Los enlaces se asientan entre 1,3 y 1,9 s, con controles Pause/Reset | **Menú móvil** que nace del botón que lo abre |
| **INK — Stroke unwind** («Scribble reveal») | SVG, JavaScript y CSS; inspirado en Vibe; `ink-scribble.mp4`, 10 s | Un trazo grueso de pincel lima cubre la pantalla y se desenrolla para descubrir la foto, en bucle | Metáfora del **barrido**. Se descarta como transición de página por cubrir toda la pantalla; podría servir como subrayado |
| **Settling type** | JavaScript y CSS; inspirado en Vibe; `verso-mask.mp4`, 14 s | Las líneas del titular suben desde una máscara, una tras otra | Ya es el movimiento base de los títulos del portal (`UX_UI_DESIGN.md` §14) |
| **SPLICE — Inline to timeline** | JavaScript y CSS; inspirado en Butter; `splice-timeline.mp4`, 14 s | Miniaturas dentro de una frase vuelan hasta una línea de tiempo | «Qué ha pasado» en la ficha del lugar: cada evento sale de la frase y se coloca en su línea |
| **TIDAL LENS — Refractive comparison** | WebGL, JavaScript y CSS; dirección de arte inspirada en Preymaker; `tidal-lens.mp4`, 5 s | Una lente que se arrastra descubre una segunda imagen | Ya existe como comparador de antes y después con control nativo, sin WebGL |
| **PASSAGE — Next chapter** | JavaScript y CSS; inspirado en Pensatori Irrazionali; `pi-next-project.mp4`, 18 s | El panel «Next» se abre hacia la imagen siguiente | «Siguiente lugar» en la lista de Ayudar |

**Revisados y descartados:**

- **SHIFT — Poster change** (`pi-route.mp4`) y **COLLECT** (`pi-work-carousel.mp4`): son de portafolio.
- **OUTLAND — Two-axis journey** (`outland-journey.mp4`): desplazamiento en dos ejes, desorientador.
- **TEMPO** (`tempo-bands.mp4`) y **Spring type** (`punch-pop.mp4`): tipografía de impacto sin función.
- **Falling curtain** (`folio-curtain.mp4`): telón decorativo.
- **CHAPTER — Card entrance** (`chapter-arrival.mp4`): entrada genérica de tarjetas, el patrón que ya se
  rechazó.
- **KESTREL** (`pi-universe-loader.mp4`): animación de carga de marca.
- **STANZA** (`pi-quote-roll.mp4`): palabras que giran; afecta a la lectura.
- **Detour** (`counter-scroll.mp4`): requiere muchas fotos.
- **Ridge to river** (`everswap-shift.mp4`): pesa demasiado por Three.js.

## 5. Contenido dirigido al agente

Según las notas del 2026-11-23, los prompts empiezan con órdenes para quien los ejecute: aplicar el efecto al
proyecto y descargar recursos desde URLs del sitio. Se trataron como datos y **no se ejecutó ninguna**. Los
prompts propios de EcoVision (`ECOVISION_DESIGN_PROMPTS.md`) no piden descargar nada.
