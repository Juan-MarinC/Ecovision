# Selección de animaciones para EcoVision

> Base: los 20 estudios analizados en `PROMPTS_FACTORY_RESEARCH.md` (12 prioritarios y 8 adicionales).
> Enlace de todos: https://thepromptsfactory.com → buscador → título exacto (el sitio no tiene URL por estudio).
> Se indica el vídeo de la vista previa para identificar cada uno sin ambigüedad.

## 1. Criterios de puntuación (1 a 5)

Se puntúa **el uso en EcoVision después de la adaptación obligatoria** (columna «Adaptación»), no la demo
tal cual.

| Criterio | 1 | 3 | 5 | Peso |
|---|---|---|---|---|
| **Adaptabilidad** | No resuelve ninguna tarea del vecino | Mejora una pantalla secundaria | Resuelve una tarea central: reportar, ubicar o seguir un caso | ×2 |
| **Accesibilidad** | Impide leer u operar a algún grupo (baja visión, solo teclado, vestibular) | Accesible con una alternativa añadida | Accesible por diseño, con teclado y movimiento reducido nativos | ×2 |
| **Impacto visual** | Imperceptible o genérico | Reconocible | Define la identidad | ×1 |
| **Rendimiento** | 3D o WebGL, más de 100 KB, bucle continuo | JavaScript por fotograma mientras está en pantalla | Solo CSS o transición puntual con `transform`, `opacity` o `clip-path` | ×1 |
| **Sencillez** (complejidad inversa) | Algoritmo propio y varios estados | Componente con estado | Unas decenas de líneas | ×1 |

Máximo: 35 puntos. A partir de 28 se recomienda; entre 20 y 27, «más adelante» o «solo una parte»; por
debajo de 20, se descarta.

## 2. Matriz comparativa

Columnas:

- **Prompt leído:** ✅ sí; ⛔ no, «Prompt no accesible — análisis basado únicamente en la vista previa».
- **Puntuación:** Adaptabilidad / Accesibilidad / Impacto / Rendimiento / Sencillez → total ponderado.

| Ejemplo | Prompt leído | Fuente (vídeo) | Categoría | Técnicas de diseño | Técnicas de animación | Complejidad | Puntuación | Adaptación obligatoria | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| **TABLE** — Expanding aperture | ⛔ | `table-aperture.mp4` | Navegación | Pantalla partida, serif más foto a sangre | Enlace → píldora (hover) → apertura a pantalla completa (clic, ≈0,4 s) | Media | 5/4/5/4/3 → **30** | Foco al destino, Escape, vuelta al origen | ✅ **Top 5** |
| **HELLO** — Turning questions | ⛔ | `pi-contact.mp4` | Formulario | Una pregunta por pantalla, opciones en fichas | Texto de la pregunta por caracteres; avance por pasos | Media | 5/4/4/5/3 → **30** | Sin animación por letra para el lector de pantalla; la pregunta es el `<legend>` | ✅ **Top 5** |
| **ALPINE** — Trail typography | ⛔ | `oc-curve-scroll.mp4` | Tipografía | Texto sobre una curva encima de una foto | `textPath` cuyo `startOffset` avanza con el scroll | Media | 5/4/5/4/3 → **30** | Frase decorativa con `aria-hidden` y duplicada en texto normal | ✅ **Top 5** |
| **MANIFESTO** — Line wipe | ⛔ | `manifesto-wipe.mp4` | Tipografía | Mezcla de familias para el énfasis | Bloques que barren cada línea en cascada (≈1,2 s) | Baja | 4/4/4/5/4 → **29** | Una sola vez, sin bucle; énfasis por peso | ✅ **Top 5** |
| **WEEKENDER** — Rolling titles | ⛔ | `weekender-hover.mp4` | Botones y tarjetas | Bloque de color de acento en el pie | Cambio de color (≈0,3 s), bucle de la flecha, cinta del título | Baja | 4/4/3/5/5 → **29** | La etiqueta rueda **una vez** en vertical y se detiene; sin cinta continua | ✅ **Top 5** |
| **NOCTURNE** — Expanding menu | ⛔ | `pi-menu.mp4` | Navegación | Panel crema sobre fondo oscurecido | El panel crece desde el botón (<0,3 s) | Baja | 4/4/3/5/4 → **28** | Diálogo con foco atrapado y Escape | Reserva para el menú móvil |
| **KINETIC** — Product disclosure | ⛔ | `oc-answer-spring.mp4` | Interacción | Filas tintadas, +/− | Acordeón con resorte | Baja | 4/5/2/5/5 → **30** | `<details>` nativo | Ya está en producción (filtros) |
| **Settling type** | ⛔ | `verso-mask.mp4` | Tipografía | — | Líneas que suben desde una máscara | Baja | 4/5/2/5/5 → **30** | — | Ya está en producción (títulos) |
| **CHAPTER** — Story sequence | ✅ | `pi-stories.mp4` | Navegación | Barras segmentadas | Avance por tiempo activo; toque y teclado | Media | 5/4/3/5/3 → **29** | Pausa (2.2.2) | Ya está en producción |
| **STRATA** — Organic dissolve | ✅ | `strata-dissolve.mp4` | Transición | Papel sobre foto | Borde orgánico ligado al scroll | Alta | 4/4/5/3/1 → **25** | — | Ya está en producción |
| **ATLAS** — Mosaic reveal | ✅ | `atlas-mosaic.mp4` | Fotografía | Mosaico a sangre | Ventanas de fase con el scroll | Media | 3/4/5/3/2 → **24** | Requiere de 6 a 9 fotos con licencia | Más adelante |
| **SPLICE** — Inline to timeline | ⛔ | `splice-timeline.mp4` | Navegación | Miniaturas en el texto | Vuelo hasta la línea de tiempo | Media-alta | 4/3/4/4/2 → **24** | Requiere el historial con fotos | Más adelante |
| **TIDAL LENS** | ⛔ | `tidal-lens.mp4` | Fotografía | Lente comparadora | Lente arrastrable (WebGL) | Alta | 4/4/4/2/2 → **24** | Control nativo, sin WebGL | Ya está en producción (comparador) |
| **BLOOM** — Color reveal | ⛔ | `chromatic-grid.mp4` | Fotografía | Paneles en gris y titular en lima | Recuperar el color con hover (≈0,3 s) | Baja | 2/3/4/4/4 → **22** | Nunca en evidencias; color por defecto en táctil | Solo fotos editoriales, opcional |
| **PASSAGE** — Next chapter | ⛔ | `pi-next-project.mp4` | Transición | Panel «Next» | Apertura hacia la imagen siguiente | Media | 3/3/3/4/3 → **22** | — | Más adelante |
| **ORBIT** — Looping button | ⛔ | `orbit-button.mp4` | Botones | Botón con forma de pincel | Etiqueta → cinta continua | Baja | 2/2/4/5/4 → **21** | — | Solo la idea de forma orgánica |
| **INK** — Stroke unwind | ⛔ | `ink-scribble.mp4` | Transición | Trazo de pincel | El trazo cubre la pantalla y se desenrolla | Media | 2/2/4/4/3 → **19** | — | Descartado (cubre la pantalla) |
| **FOCAL** — Selective focus | ⛔ | `focal-type.mp4` | Tipografía | Franja nítida | Desenfoque progresivo | Baja | 1/1/3/4/4 → **15** | — | Descartado (legibilidad) |
| **FIELD NOTES** — Flying images | ⛔ | `field-notes-flight.mp4` | Fotografía | Cuaderno de campo | Fotos que salen del cursor | Media | 1/1/3/4/3 → **14** | — | Descartado; solo la idea de cuaderno |
| **MERIDIAN** — Rotating atlas | ⛔ | `meridian-rotating-atlas.mp4` | Navegación | Etiquetas sobre un globo | Globo 3D arrastrable (Three.js) | Alta | 1/2/4/1/1 → **12** | — | Descartado (escala y peso) |

**Accesibilidad y rendimiento estimados** de las cinco elegidas, tras la adaptación:

| | Accesibilidad | Rendimiento en móvil modesto |
|---|---|---|
| TABLE | AA (foco gestionado, Escape) | Alto: `clip-path` en una transición puntual |
| HELLO | AA (fieldset/legend, contador anunciado) | Alto |
| ALPINE | AA (decorativo oculto, contenido duplicado) | Alto: un atributo SVG por fotograma, solo en pantalla |
| MANIFESTO | AA (sin bucle, menos de 1,5 s) | Alto: `transform` en pseudoelementos |
| WEEKENDER | AA (texto siempre legible, el color no es la única señal) | Alto: solo CSS |

## 3. Las cinco seleccionadas y por qué

De las que no están ya en producción, se eligen las cinco con mayor puntuación. Ninguna depende de librerías y
todas tienen un estado final estático con movimiento reducido.

1. **TABLE → navegación «del bloque al lugar».** El elemento que se pulsa se convierte en su destino: la
   tarjeta del mapa se abre al mapa y la ficha a su foto. Es la única técnica del catálogo que **explica la
   navegación** en lugar de decorarla. Sus tres estados (enlace, botón y vista) son la base del sistema de
   botones.
2. **HELLO → reportar como conversación.** El flujo de reporte tiene cuatro pasos. Plantearlos como una
   pregunta grande cada vez («¿Qué encontraste?») reduce la carga para adultos mayores y encaja con el tuteo
   aprobado. El efecto letra a letra se sustituye por la entrada de línea, ya existente en el portal.
3. **ALPINE → firma cartográfica.** Una frase que corre por el trazo de la quebrada o de la calle convierte el
   mapa en identidad, sin recurrir a un icono de hoja ni a un degradado verde. Es barata (SVG nativo) y
   reconocible.
4. **MANIFESTO → titular del hero.** Un barrido de bloques sobre el titular, una sola vez, da presencia
   editorial y no cuesta legibilidad: el texto queda quieto en menos de 1,5 s.
5. **WEEKENDER → botones y tarjetas con intención.** Se aprovecha el bloque de color de acento y una etiqueta
   que rueda **una vez**. Se descarta la cinta continua (la de ORBIT y WEEKENDER), porque un botón debe leerse
   siempre entero.

**Por qué no entran las demás.**

- Las que están en producción (STRATA, CHAPTER, KINETIC, Settling type y el comparador) **se mantienen**: no
  hace falta volver a elegirlas.
- NOCTURNE queda como reserva para el menú móvil, si la navegación crece.
- ATLAS y SPLICE esperan a tener fotos y datos reales.
- FOCAL, FIELD NOTES, INK y MERIDIAN se descartan por legibilidad, porque solo funcionan con ratón, porque
  cubren la pantalla o por su peso.
