# Investigación de movimiento e interacción: The Prompts Factory

> **Estado (2026-11-23): §7 aprobada y aplicada al portal ciudadano** (ver `UX_UI_DESIGN.md` §14), salvo
> las historias de recuperación, que esperan un endpoint público. Fuente: https://thepromptsfactory.com, biblioteca de 111 estudios de animación.
> Se revisó con el navegador integrado, una pieza a la vez y desde la interfaz del sitio.

## 0. Método y límites

- **Vistas previas.** Cada estudio tiene un vídeo grabado y una ficha técnica con la tecnología y su
  referencia de origen. De cada vídeo se extrajeron 8 fotogramas, siempre a través de la interfaz pública.
  Las duraciones de §2 y §3 están **medidas en esos fotogramas** y son aproximadas. Los valores exactos
  solo aparecen en los tres prompts leídos.
- **Prompts.** Copiarlos exige una cuenta. El plan gratuito permite 3 copias al mes, así que el responsable
  inició sesión y se copiaron 3: STRATA, ATLAS y CHAPTER, elegidos por ser los que más aplican a EcoVision.
  Los otros 17 se marcan como **«Prompt no accesible — análisis basado únicamente en la vista previa»**.
- **Términos del sitio.** Permiten adaptar los prompts para aprender. Prohíben redistribuir la biblioteca y
  extraer contenido con scraping. Para un producto exigen una implementación propia, con recursos propios.
  Por eso este documento **parafrasea** los prompts y no los copia. Tampoco se usa ninguna imagen del sitio.
- **Contenido dirigido al agente.** Los prompts abren con órdenes para quien los ejecute: aplicar la animación
  al proyecto y descargar recursos de URLs del sitio. Se trataron como datos y **no se ejecutó ninguna**.
- **Brief incompleto.** El brief del responsable llegó cortado en la Fase 3-D («por qué el…»). La parte D
  (§4) se completó con el criterio más probable: por qué estos prompts producen resultados consistentes.

## 1. Catálogo y correspondencia con el brief

Los 12 ejemplos pedidos existen, aunque con estos matices:

- ORBIT se llama «Looping button animation».
- STRATA tiene dos estudios. «Organic dissolve» es el pedido; «Perspective image stack» es otro.
- BLOOM es «Chromatic grid».

## 2. Los 12 ejemplos prioritarios

Columnas:

- **Tecnología:** la que declara la ficha del estudio.
- **Prompt:** ✅ leído; ⛔ «Prompt no accesible — análisis basado únicamente en la vista previa».
- **Encaje:** cuánto sirve a EcoVision (alto, medio, bajo o no).

| Estudio | Qué hace (observado) | Disparador | Tecnología | Prompt | Encaje |
|---|---|---|---|---|---|
| **MANIFESTO** (Line wipe) | Bloques de color barren cada línea del titular en cascada, crecen y se retiran, y dejan el texto a la vista (~1,2 s) | Carga | JS, CSS | ⛔ | Medio: titular de la portada |
| **WEEKENDER** (Rolling titles) | Tarjetas con foto cuyo pie cambia a color de acento y cuyo título rueda | Hover | JS, CSS | ⛔ | Bajo: tarjetas de tipo de residuo |
| **FOCAL** (Selective focus) | Desenfoca el texto fuera de una franja; un interruptor alterna «Focus» y «Clear» | Botón | JS, CSS | ⛔ | **No:** el desenfoque daña la legibilidad (baja visión) |
| **ORBIT** (Looping button) | Al pasar el cursor, el texto del botón se convierte en una cinta continua separada por asteriscos | Hover | JS, CSS | ⛔ | Bajo: dificulta leer el botón principal |
| **TABLE** (Expanding aperture) | Diseño partido (texto y foto); el botón abre la foto a pantalla completa con un titular nuevo y vuelve atrás | Clic | JS, CSS | ⛔ | **Alto:** de la tarjeta del mapa al mapa completo |
| **KINETIC** (Product disclosure) | Acordeón con apertura de tipo resorte | Clic | JS, CSS | ⛔ | **Alto:** filtros, «Antes de empezar», ayuda |
| **ATLAS** (Mosaic reveal) | Fragmentos de foto salen hacia las esquinas; la frase se separa y una foto central crece hasta formar un mosaico a pantalla completa; se revierte al volver | Scroll | JS, CSS | ✅ | **Alto:** del barrio a sus lugares |
| **FIELD NOTES** (Flying images) | Fotos que salen del cursor, crecen sobre un paisaje y vuelven | Cursor | JS, CSS | ⛔ | **No:** decorativo y solo para ratón |
| **BLOOM** (Color reveal) | Paneles en gris que recuperan el color bajo el cursor | Hover | SVG, JS, CSS | ⛔ | Medio: antes en gris, después en color |
| **CHAPTER** (Story sequence) | Historias con barras de progreso segmentadas, avance cada 5 s, toque a izquierda o derecha y un reproductor de película | Tiempo, toque, teclado | JS, CSS | ✅ | **Alto:** historias de recuperación |
| **STRATA** (Organic dissolve) | Panel de papel con texto («A world worth protecting») que se disuelve con un borde orgánico y descubre una foto de bosque; reversible | Scroll | JS, CSS | ✅ | **Alto:** portada, de la cal a la ladera |
| **MERIDIAN** (Rotating atlas) | Globo 3D que se arrastra, con etiquetas de lugares | Arrastre | Three.js | ⛔ | **No:** escala global; el barrio ya tiene MapLibre |

## 3. Candidatos adicionales del catálogo (8)

Elegidos por su encaje con un servicio editorial, cartográfico y de participación, no por lo espectaculares.

| Estudio | Qué hace (observado) | Tecnología | Prompt | Uso posible en EcoVision |
|---|---|---|---|---|
| **TIDAL LENS** (Refractive comparison) | Una lente que se arrastra descubre una segunda imagen; tiene un deslizador | WebGL | ⛔ | **Antes y después de una limpieza** en la ficha del lugar (versión propia sin WebGL) |
| **Settling type** | Las líneas del titular suben desde una máscara, una tras otra, al llegar con el scroll | JS, CSS | ⛔ | **Movimiento base de los titulares** en todo el portal: sutil y barato |
| **SPLICE** (Inline to timeline) | Miniaturas dentro de la frase vuelan hasta una línea de tiempo | JS, CSS | ⛔ | El historial de un lugar: cada evento se coloca en su línea |
| **PASSAGE** (Next chapter) | El panel «Next» se abre en túnel hacia la imagen siguiente | JS, CSS | ⛔ | «Siguiente lugar» en la lista de Ayudar |
| **Ridge to river** | Vuelo de la montaña a la vista aérea de un río, con el scroll | Three.js | ⛔ | De la ladera a la quebrada: muy evocador, pero pesado; queda para después |
| **DETOUR** (Counter columns) | Columnas de fotos que se mueven en sentidos opuestos con el scroll | JS, CSS | ⛔ | Bajo: requiere muchas fotos reales |
| **THE OTHER SIDE** (Ink reveal) | Mancha de tinta que tapa y luego descubre | WebGL | ⛔ | Bajo: STRATA consigue lo mismo sin WebGL |
| **MARGIN** (Print peel) | La esquina de una imagen se despega como papel | Three.js | ⛔ | Bajo: idea de «voltear» de antes a después, cubierta mejor por TIDAL LENS |

## 4. Análisis de los tres prompts leídos

### 4.1 Arquitectura común: dos capas

Los tres prompts tienen la misma estructura:

1. **Preámbulo de integración, idéntico en los tres** (los primeros ~4.300 caracteres coinciden):
   - inspeccionar el proyecto antes de editar;
   - distinguir entre un proyecto vacío y un producto existente;
   - en un producto existente, proponer el sitio exacto y pedir **una sola confirmación**, con una frase de
     ejemplo;
   - conservar la tipografía, los colores, el contenido, las rutas y las imágenes del producto;
   - no importar adornos de la demo (rejillas, pies de foto, bordes, selección persistente);
   - un «contrato de movimiento» que fija la jerarquía: estas reglas mandan sobre los detalles de la demo, pero
     las duraciones, curvas, correspondencias con el scroll, escalonado, reversión y movimiento reducido se
     conservan.
2. **Especificación del efecto**, propia de cada estudio:
   - el mecanismo de origen;
   - las fórmulas;
   - el comportamiento en móvil y con movimiento reducido;
   - los controles;
   - el rendimiento;
   - una matriz de verificación.

### 4.2 STRATA: disolución orgánica (técnica algorítmica)

- **Objetivo y composición.** Una sección de 100 svh fijada (sticky) dentro de un recorrido de 250 svh. Abajo
  está la foto y encima el papel con el texto.
- **Movimiento.** El progreso sale de la posición del recorrido, limitado entre 0 y 1, y se revierte solo al
  volver hacia arriba. El umbral que decide dónde desaparece el papel baja según el progreso. Además se deforma:
  - con la velocidad del scroll;
  - con una «fase de vida» que hace respirar el borde.
- **Técnica nombrada con exactitud.** El prompt describe paso a paso cómo calcular ese borde orgánico:
  - genera un ruido coherente con semilla, deformado en dos octavas;
  - convierte ese ruido en un campo;
  - traza el contorno con marching squares, resolviendo los casos ambiguos;
  - suaviza el contorno con curvas cuadráticas;
  - lo recorta con `clip-path: path(evenodd)`.
  
  Incluye las fórmulas del ruido y la tabla de casos del contorno.
- **Restricciones negativas.** No vale una onda SVG falsa ni un shader, y no es una simulación de fluidos.
- **Estados extremos forzados.** El papel queda entero con el progreso en 0 y desaparece del todo en 1.
- **Interacción.** Un puntero fino genera ondas según su velocidad vertical. El tacto se ignora para no
  romper el scroll nativo.
- **Rendimiento.** Bucle de animación limitado a 30 fps, que se detiene en estos casos:
  - la sección queda fuera de pantalla;
  - la pestaña se oculta;
  - hay un modal abierto;
  - el usuario pausa la animación;
  - está activo el movimiento reducido.
  
  Además, reutiliza arreglos tipados y guarda en caché el campo calculado.
- **Accesibilidad.** Botones reales de Pausa y Repetir, con `aria-pressed`. Con movimiento reducido, cambio
  instantáneo entre escenas a mitad del recorrido. Si el navegador no admite `path()`, cae a un barrido simple.
- **Verificación.** Tres tamaños de pantalla (1440×1000, 390×844 y 820×1180), en ambos sentidos, con tacto real y
  sin desbordes.

### 4.3 ATLAS: mosaico (coreografía por fases)

- **Mecanismo.** Un recorrido de unas 3,25 pantallas de alto. Cada elemento se anima solo dentro de su propia
  ventana de progreso: la marca sale en una franja, el primer titular en otra, las palabras se separan en una
  tercera, y el mosaico se recorta de `inset 50%` a 0 mientras pasa de 90/49 a escala 1.
- **Divulgación de la adaptación.** El prompt reconoce en qué difiere del original: sustituye los resortes de
  Framer Motion por un suavizado exponencial y aclara que no son trayectorias idénticas. También pide no afirmar
  paridad píxel a píxel.
- **Móvil.** Por debajo de 64 rem el original omite el mosaico. El prompt conserva una portada compuesta en
  una pantalla y añade un botón accesible para lanzar la animación.
- **Controles.** Saltar la animación, Pausa/Reproducir y Repetir, fuera de la imagen. Con movimiento reducido,
  el mosaico aparece terminado.
- **Integración.** Un controlador con estado explícito, una función de render, espera a decodificar las
  imágenes y limpieza al desmontar.

### 4.4 CHAPTER: secuencia de historias (máquina de estados por tiempo)

- **Composición.** Geometría en porcentajes de la sección, con tres variantes (normal, ancha y teléfono), y
  colores en hexadecimal.
- **Estado.** El índice sale del tiempo activo transcurrido, sin contar las pausas, en bloques de 5.000 ms. Las
  barras pasadas quedan llenas, la actual se va llenando y las futuras están vacías.
- **Interacción precisa:**
  - tocar la mitad izquierda o derecha retrocede o avanza;
  - las flechas del teclado hacen lo mismo;
  - mantener pulsado más de 150 ms pausa;
  - una pulsación corta navega;
  - se evita la doble navegación que provoca el clic sintético.
- **Restricción explícita.** El cambio de imagen es directo, sin máscara ni fundido inventados.
- **Reproductor.** Tiene controles accesibles que se ocultan tras 3 s, pero siguen disponibles con el foco.
  Escape lo cierra.
- **Requisitos generales:**
  - controles de al menos 16 px;
  - áreas táctiles de 44 px;
  - un solo reloj de animación que tiene en cuenta la visibilidad;
  - limpieza de listeners y recursos al desmontar.

### 4.5 Por qué funcionan (ingeniería de prompts)

1. **El estado depende del progreso, no de una línea de tiempo.** Cada propiedad es una función del progreso
   del scroll o del tiempo activo. Eso elimina la ambigüedad del tipo «anima suavemente» y hace que la
   animación sea reversible por construcción.
2. **Ventanas de fase numéricas.** «Este elemento sale entre 0,05 y 0,40» es verificable. «Sale al principio» no
   lo es.
3. **Restricciones negativas contra los atajos del modelo:** «no es una onda SVG falsa», «sin fundido
   inventado», «no añadas secciones». Cierran las salidas fáciles con las que un modelo imitaría el efecto.
4. **Extremos forzados.** Fijar el estado exacto en 0 y en 1 evita que el efecto quede a medias.
5. **Jerarquía de instrucciones declarada.** El contrato de movimiento dice qué gana en caso de conflicto: las
   reglas de integración frente a los detalles de la demo.
6. **Paso de verificación integrado.** La matriz de tamaños, el tacto real, el sentido inverso y el movimiento
   reducido obligan al agente a comprobar su trabajo.
7. **Honestidad sobre las diferencias.** El bloque de adaptación evita que el resultado se presente como una
   copia fiel.
8. **Rendimiento y limpieza como requisito, no como sugerencia:** límite de fps, pausa fuera de pantalla y
   teardown.

**Debilidades que no hay que copiar:**

- **Sintaxis telegráfica**, con palabras pegadas (por ejemplo, «follow.13 perframe»). Ahorra caracteres, pero
  invita a errores de lectura.
- **Identificadores internos del sitio de origen**, como números de módulo, que no aportan nada.
- **Órdenes de descargar recursos remotos**, que chocan con nuestra CSP y con nuestra política de licencias.
- **Marcas de terceros como referencia** (A24 y otras): según los propios términos del sitio, esa mención no
  da permiso de uso.

### 4.6 Plantilla de prompt para los efectos de EcoVision

Adoptar la estructura y descartar las debilidades. Cada efecto se especifica con estos apartados:

1. **Objetivo:** qué necesidad del vecino resuelve.
2. **Ubicación:** página, componente y qué contenido real usa.
3. **Modelo de estado:** progreso (scroll, tiempo o puntero) → propiedades, con extremos forzados.
4. **Tabla de fases:** ventana de progreso por elemento.
5. **Interacción:** puntero, tacto y teclado.
6. **Móvil:** qué se simplifica.
7. **Movimiento reducido:** el estado final directo.
8. **Rendimiento:** presupuesto de fps, pausa fuera de pantalla y sin dependencias nuevas.
9. **Accesibilidad:** controles reales, foco y textos.
10. **Restricciones negativas.**
11. **Matriz de verificación:** 390×844, 820×1180 y 1440×1000, axe, sentido inverso.
12. **Limpieza al desmontar.**

## 5. Calidad comparada

Columnas:

- **Accesibilidad:** cómo queda si se implementa como dice el prompt o como se ve en la vista previa.
- **Rendimiento en móvil de gama baja:** estimado según la técnica.

| Estudio | Originalidad | Claridad de interacción | Complejidad | Accesibilidad | Rendimiento en móvil de gama baja | Reutilización |
|---|---|---|---|---|---|---|
| STRATA | Alta | Alta (es scroll) | Alta (algoritmo) | Buena (pausa, movimiento reducido, alternativa) | Media (CPU a 30 fps) | Alta |
| ATLAS | Media | Alta | Media | Buena (saltar, pausar, móvil simplificado) | Media | Media (faltan fotos) |
| CHAPTER | Media | Alta | Media | Buena (teclado, mantener pulsado) | Alta | Alta |
| TIDAL LENS | Alta | Media | Alta (WebGL) | Requiere una alternativa con deslizador | Baja con WebGL; alta en versión CSS | Alta |
| Settling type | Baja | Alta | Baja | Buena | Alta | Muy alta |
| KINETIC | Baja | Alta | Baja | Buena con `<details>` | Alta | Muy alta |
| TABLE | Media | Alta | Media | Buena | Alta | Alta |

## 6. Restricciones de EcoVision que filtran todo lo anterior

- **Público:** vecinos de todas las edades, muchos con móviles modestos y datos limitados. Cada efecto necesita
  movimiento reducido, alternativa sin JavaScript pesado y ninguna dependencia nueva.
- **Contenido real:** no se usan las fotos de las demos ni de bancos de imágenes. Las del barrio requieren
  licencia, y en ellas no puede haber rostros reconocibles ni placas de vehículo.
- **Sin datos inventados.** Las historias de recuperación necesitan un endpoint público con fotos aprobadas,
  que hoy no existe.
- **CSP estricta, solo recursos propios:** no se cargan recursos de terceros.
- **Encaje con la dirección vigente** (UX §13: servicio público digital, sobrio, con Work Sans): el movimiento
  debe aclarar, no decorar.

## 7. Propuesta para el rediseño (pendiente de aprobación)

Movimiento con propósito, de menos a más. Cada efecto, implementado desde cero con la plantilla de §4.6:

1. **Base en todo el portal (barata):**
   - titulares que entran con máscara de línea (Settling type);
   - acordeones con resorte para los filtros, la ayuda y «Antes de empezar» (KINETIC);
   - transición de vista entre páginas con la View Transitions API, que es nativa.
2. **Portada:** disolución orgánica de la cal hacia la foto de Castilla con el scroll (STRATA). La versión
   propia es más simple que la original: no tiene bucle continuo, ondas del puntero ni influencia de la
   velocidad. El umbral depende solo del progreso, e incluye la alternativa de barrido y el movimiento reducido.
3. **Mapa:** la tarjeta del mapa se abre al mapa completo (TABLE), con los filtros en un panel lateral.
4. **Ficha del lugar:** lente o deslizador de antes y después de la limpieza (TIDAL LENS en versión CSS,
   con un `input range` como control accesible). Solo cuando el lugar tenga fotos de antes y después
   aprobadas.
5. **Historias de recuperación** (cuando exista el endpoint): secuencia de capítulos con barras, toque y
   teclado (CHAPTER).
6. **Descartados:**
   - FOCAL, FIELD NOTES, ORBIT y MERIDIAN, por legibilidad, porque solo funcionan con ratón o por escala;
   - los estudios con WebGL o Three.js, por peso.

El rediseño visual completo (todas las pantallas del portal y del panel) se haría por fases sobre esta
base, empezando por la portada y el mapa.
