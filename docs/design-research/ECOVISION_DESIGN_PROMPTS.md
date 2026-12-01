# Prompts de diseño para EcoVision

> Prompts originales para el portal ciudadano (`frontend/citizen-web`: React, Vite, TypeScript y Tailwind 4).
> Aplican los patrones de `PROMPT_ENGINEERING_PATTERNS.md`. **No usarlos hasta que el responsable apruebe la
> dirección** (paleta y técnicas). Cada uno resuelve un solo efecto.

## Bloque común

Va al principio de **todos** los prompts, antes de la parte específica.

```text
CONTEXTO FIJO — EcoVision Medellín, portal ciudadano (frontend/citizen-web, React + Vite + TS + Tailwind 4).
Vecinos de todas las edades reportan basura en la calle; móviles modestos, datos limitados.

Antes de editar: lee src/index.css (tokens), src/components/ui.tsx y la página afectada. Reutiliza lo
existente; no dupliques componentes.

Reglas que mandan sobre cualquier detalle de este prompt:
- Sin dependencias nuevas. Solo recursos propios (CSP estricta): nada de fuentes, imágenes ni scripts remotos.
- Tipografía: Work Sans variable ya alojada. Sin itálica sintética.
- WCAG 2.2 AA: contraste ≥ 4,5:1 en texto y ≥ 3:1 en bordes de control; foco visible (anillo 3 px tinta,
  offset 2 px) en todo lo interactivo; objetivos ≥ 44×44 px.
- prefers-reduced-motion: reduce → estado final inmediato, sin transiciones de movimiento.
- Animar solo transform, opacity, clip-path, background-color. Nada de bucles mientras la sección está fuera
  de pantalla o la pestaña oculta.
- Textos en español, tuteo, sin mayúsculas en etiquetas, sin la expresión "punto crítico", sin cifras
  inventadas.
- Fotos de evidencia de reportes: nunca filtros, gris, duotono, desenfoque ni recorte sin acceso a la imagen
  completa.
- No tocar backend, rutas ni contratos de API.

Al terminar: npm run lint, npm test y npm run build; captura en 390×844 y 1440×1000; axe sin violaciones.
Informa qué probaste y qué no.
```

## 1. Hero editorial animado

```text
OBJETIVO
Portada (src/pages/Landing.tsx): que en tres segundos se entienda "esto es de mi barrio y aquí cuento lo que
veo". Tono de periódico de barrio, no de startup.

COMPOSICIÓN — escritorio ≥ 1024 px, rejilla de 12 columnas, gap 24 px
- Col 1–7: antetítulo "Castilla · Medellín" (14 px, 600, tabular), titular h1 en 4 líneas exactas:
  "Si ves basura" / "en la calle," / "cuéntaselo" / "al barrio." — 96 px (clamp(44px, 7vw, 96px)), peso 800,
  letter-spacing -0.03em, line-height .95. La palabra "barrio" va en un bloque de color de acento
  (padding 0 .12em) con texto en el color que dé ≥ 4,5:1.
- Bajo el titular: botón Sello "Reportar" y enlace-apertura "Explorar el mapa" (prompt 2).
- Col 8–12: foto /photos/castilla-calle-1280.webp en vertical (aspect-ratio 4/5), a sangre hasta el borde
  derecho del viewport, 64 px más alta que el bloque de texto. Crédito visible debajo: "Foto: José David Román
  Ramírez · CC BY 3.0". Esquina inferior izquierda de la foto: "6,29° N · 75,57° O" (14 px, tabular,
  sobre una placa del color de fondo).
- Capa SVG decorativa (aria-hidden="true") con una curva que nace dentro de la foto, pasa bajo el titular y
  sale por el borde izquierdo; sobre ella <textPath> con "la quebrada · la cuadra · el parque · la esquina ·
  tu calle ·" (14 px, 600, color secundario). Ver prompt 6 para su movimiento.

ESTADOS Y MOVIMIENTO (una sola vez, en la primera pintura)
- t = 0: cada línea del h1 tapada por un bloque de acento con transform: scaleX(0), origen izquierda.
- Por línea i (i = 0..3), inicio = 90 ms × i:
  0–300 ms: bloque scaleX 0 → 1 (origen izquierda) — el texto sigue oculto (opacity 0).
  300 ms: texto opacity 1 (instantáneo, debajo del bloque).
  300–600 ms: bloque scaleX 1 → 0 con origen derecha. Curva cubic-bezier(.7,0,.2,1).
- Foto: clip-path inset(0 0 100% 0) → inset(0) en 700 ms, empieza a 200 ms, cubic-bezier(.2,.7,.2,1).
- Todo termina antes de 1 200 ms (3 × 90 + 600 + 700 de la foto desde 200 → 900 ms). Sin bucle, sin repetir al volver a la página en la misma sesión.

MÓVIL ≤ 640 px
Foto arriba a sangre, altura 52svh, object-position que muestre la calle. Debajo, una banda de color de
fondo que sube 32 px sobre la foto con el titular (44 px). La curva solo cruza la foto. Botones en columna,
ancho completo.

RESTRICCIONES NEGATIVAS
- No uses un vídeo de fondo, un degradado sobre la foto ni texto encima de la foto en escritorio.
- No animes letras sueltas ni pongas el titular en bucle.
- No inventes cifras ni sellos de confianza.

ACCESIBILIDAD
El h1 es texto real desde el primer render (los bloques son pseudoelementos). Reduced motion: sin bloques,
foto visible. El orden del DOM es titular → acciones → foto.

CRITERIOS DE ACEPTACIÓN
- [ ] En 1440×1000 el titular ocupa 4 líneas exactas (cada .ln en una sola línea) y la foto rompe la rejilla por abajo.
- [ ] En 390×844 título y botón principal están por encima del pliegue.
- [ ] La animación termina < 1,2 s y no se repite al reabrir la portada en la misma pestaña.
- [ ] Crédito de la foto visible sin interacción. axe: 0 violaciones.
```

## 2. Botones con interacción avanzada

```text
OBJETIVO
Tres botones con intención, en src/components/ui.tsx, sustituyendo los estilos actuales sin cambiar sus props
públicas: Sello (acción principal), Apertura (secundario que abre un panel) y Trazo (navegación).

GEOMETRÍA COMÚN
min-height 52 px, padding 0 24 px, border-radius 4 px (no píldora), texto 18 px peso 650, gap icono 10 px,
icono 22 px con aria-hidden. Foco: outline 3 px tinta, outline-offset 2 px.

SELLO — "Reportar"
- Reposo: fondo acento, texto en el color de mayor contraste (≥ 4,5:1 medido), icono de cámara a la
  izquierda.
- La etiqueta va en un contenedor overflow: clip de 1 línea de alto con DOS copias apiladas (la segunda con
  aria-hidden="true").
- :hover (solo @media (hover:hover) and (pointer:fine)) y :focus-visible: ambas copias translateY(-100%) en
  220 ms cubic-bezier(.2,.7,.2,1); fondo un tono más oscuro (mismo matiz, −8 % luminosidad). Al salir, vuelven
  en 180 ms. En ningún fotograma hay menos de una etiqueta completa legible (las copias son idénticas).
- :active: translateY(1px). Sin sombras.
- Reduced motion: solo cambio de fondo.

APERTURA — "Explorar el mapa"
- Reposo: enlace de texto, subrayado de 2 px dibujado con un pseudoelemento a la altura de la línea base.
- Hover/foco: el pseudoelemento crece de 2 px al 100 % del alto (transform: scaleY, origen abajo, 240 ms) y
  el texto pasa al color de contraste sobre ese fondo: el enlace se vuelve botón.
- Clic cuando abre un panel en la misma página: el rectángulo del botón se expande hasta el rectángulo del
  panel con clip-path inset() calculado desde getBoundingClientRect (420 ms, cubic-bezier(.7,0,.2,1)); al
  terminar, foco al encabezado o al botón Cerrar del panel. Escape o Cerrar → animación inversa y el foco
  vuelve al botón. Si navega a otra ruta, usar la View Transition existente.
- Reduced motion: apertura instantánea.

TRAZO — enlaces de la cabecera
- Reposo: texto tinta. Hover/foco: línea de 3 px bajo el texto, scaleX 0 → 1 desde la izquierda en 200 ms.
- Página actual: línea fija y aria-current="page".

RESTRICCIONES NEGATIVAS
- Prohibido: texto en cinta continua (marquee), flechas decorativas, degradados, glow, sombras de color,
  píldoras, rebotes de más de un ciclo.
- No dependas del hover para comunicar nada: en táctil el botón ya es claro en reposo.

CRITERIOS DE ACEPTACIÓN
- [ ] Contraste medido de texto/fondo en reposo y hover ≥ 4,5:1 en la paleta aprobada.
- [ ] Teclado: Tab muestra el mismo anillo en los tres; Enter/Espacio activan.
- [ ] Apertura: Escape cierra y el foco vuelve al origen (test en Vitest + Testing Library).
- [ ] Ningún botón cambia de tamaño entre estados (sin saltos de layout).
```

## 3. Navegación distintiva

```text
OBJETIVO
Cabecera del portal (src/components/ui.tsx o el layout que la contenga) que se reconozca como EcoVision y
funcione con una mano en el móvil.

ESCRITORIO ≥ 1024 px
- Fila 1 (se conserva): franja "¿Hay peligro? Llama al 123" + control de tamaño de letra.
- Fila 2: marca a la izquierda; en el centro, enlaces Trazo (prompt 2) "Mapa del barrio", "Ayudar",
  "Mi reporte"; a la derecha, botón Sello "Reportar". Altura 72 px, borde inferior 1 px color separador.
- Al hacer scroll hacia abajo más de 200 px, la fila 2 se compacta a 56 px (sin ocultarse) con transición de
  padding 160 ms. Nunca desaparece la acción "Reportar".

MÓVIL < 1024 px
- Fila 2: marca + botón "Menú" (texto visible, 48×48 mínimo) + Sello "Reportar" compacto (icono + texto).
- "Menú" abre un panel que nace del propio botón: clip-path desde el rectángulo del botón hasta un panel
  de ancho min(100vw − 16px, 420px) anclado arriba a la derecha, 260 ms cubic-bezier(.2,.7,.2,1); fondo
  oscurecido al 40 % con opacity.
- Panel: <dialog> modal (showModal) con foco inicial en el primer enlace, foco atrapado nativo, Escape y
  botón "Cerrar" (texto visible). Cada enlace: 24 px peso 650 + una línea de descripción en 16 px
  ("Mapa del barrio — mira qué se ha reportado cerca").
- Al cerrar, animación inversa y foco de vuelta a "Menú".

RESTRICCIONES NEGATIVAS
- Nada de menú hamburguesa sin texto, ni navegación inferior tipo app, ni ocultar la cabecera al hacer scroll.
- Sin iconos decorativos junto a los enlaces.

ACCESIBILIDAD
<nav aria-label="Principal">; el botón Menú con aria-expanded y aria-controls; reduced motion: panel sin
animación.

CRITERIOS DE ACEPTACIÓN
- [ ] 390×844: "Reportar" visible siempre; el menú se abre, atrapa el foco y Escape lo cierra.
- [ ] 1440×1000: los tres enlaces y la acción caben en una línea con la letra al 150 %.
- [ ] Test e2e (Playwright) de abrir/cerrar menú con teclado.
```

## 4. Galería fotográfica: «Cuaderno de campo»

```text
OBJETIVO
Sección de fotos editoriales del barrio y del piloto que parezca un cuaderno de campo, no un carrusel.
Nunca se usa para evidencias de reportes (eso es el componente Encuadre del final de este prompt).

CONTENIDO
Solo fotos con licencia registrada en public/photos/CREDITS.md. Cada foto: src, alt descriptivo, lugar,
fecha (o "sin fecha"), autor, licencia, y opcionalmente id del lugar en el mapa. Si hay menos de 3 fotos,
la sección muestra solo las que existan (no rellenes con stock ni con placeholders en producción).

COMPOSICIÓN — escritorio
- Rejilla de 12 col. Foto ancla: col 1–7, aspect-ratio 4/3. Foto 2: col 8–12, aspect 1/1, desplazada
  48 px hacia abajo. Foto 3: col 6–10, aspect 3/2, solapando 24 px sobre la fila anterior.
- Bajo cada foto, una ficha en 14 px tabular: "Nº 03 · Tejelo · 12 nov 2026" y en una segunda línea
  "Foto: Autor · Licencia". Si hay id de lugar, el "Nº" es un enlace a /mapa?lugar=ID.
- Marco: borde 1 px separador y 8 px de margen de color superficie (paspartú), sin sombras ni esquinas
  redondeadas.

MÓVIL
Columna única; la ancla a ancho completo; las demás al 86 % alternando alineación izquierda/derecha.

MOVIMIENTO
Ninguno ligado al cursor. Al entrar en pantalla por primera vez, cada foto revela su recorte
inset(0 0 100% 0) → inset(0) en 600 ms con 120 ms de escalonado (IntersectionObserver, umbral 0,25, una vez).
Reduced motion: sin revelado.

ENCUADRE (para evidencias)
En tarjetas de reportes la foto puede mostrarse con object-fit: cover, pero con un botón "Ver foto completa"
que abre un <dialog> con la imagen en object-fit: contain sobre fondo neutro, sin filtros. Apertura con la
técnica del prompt 2 (Apertura).

RESTRICCIONES NEGATIVAS
Sin carrusel automático, sin escala gris/duotono/desenfoque, sin parallax, sin fotos sin crédito.

CRITERIOS DE ACEPTACIÓN
- [ ] Cada foto tiene alt y crédito visibles sin interacción.
- [ ] Con 1, 2 y 3 fotos la composición no deja huecos.
- [ ] "Ver foto completa" muestra la imagen íntegra; Escape cierra y devuelve el foco.
```

## 5. Transición entre secciones: «Hilo de la quebrada»

```text
OBJETIVO
En la portada, que las secciones se lean como paradas de un mismo recorrido sin forzar el scroll.

COMPOSICIÓN
- Un <svg aria-hidden="true"> absoluto en el margen izquierdo del contenedor de la portada (escritorio:
  columna de 56 px; el contenido arranca a la derecha). Un único path vertical con 2–3 curvas suaves, trazo
  3 px color secundario, stroke-linecap round.
- Cada sección empieza con una parada: círculo de 14 px sobre el hilo + número "01", "02", "03" en 14 px
  tabular junto al título h2 real ("Reporta", "Lo revisamos", "Se limpia").

MODELO DE ESTADO
- p = progreso de la portada: (scrollY − top del contenedor + 0,5·innerHeight) / altura del contenedor,
  limitado a [0, 1].
- stroke-dasharray = longitud total (getTotalLength una vez y al redimensionar); stroke-dashoffset =
  longitud·(1 − p). p = 0 → hilo vacío; p = 1 → hilo completo (extremos forzados).
- Parada k se marca "alcanzada" (círculo lleno) cuando p ≥ posición relativa de su sección; al volver arriba se
  desmarca (estado derivado de p, sin animación aparte).
- Actualización con un listener de scroll pasivo + requestAnimationFrame, solo mientras el contenedor
  intersecta el viewport (IntersectionObserver). Sin scroll-snap, sin scroll programático.

MÓVIL < 1024 px
El hilo se sustituye por una barra de 3 px bajo la cabecera que se llena con p (transform: scaleX(p)).

REDUCED MOTION / SIN JS
Hilo completo y paradas llenas; todo legible.

CRITERIOS DE ACEPTACIÓN
- [ ] Bajar y subir produce el mismo estado para la misma posición (reversible).
- [ ] Sin listeners activos con la portada fuera de pantalla (verificado en DevTools Performance).
- [ ] Los títulos de sección siguen siendo h2 navegables con lector de pantalla.
```

## 6. Tipografía animada

```text
OBJETIVO
Dos movimientos tipográficos, y solo dos, para todo el portal.

A. BARRIDO DE TITULAR (solo el h1 de la portada; especificación de tiempos en el prompt 1)
- Implementar como utilidad reutilizable que divida el h1 en líneas DESPUÉS del layout (medir con
  Range.getClientRects o envolviendo palabras), recalculando al cambiar el ancho o el tamaño de letra.
- El texto accesible del h1 no cambia (las envolturas llevan aria-hidden solo si duplican texto; mejor no
  duplicar).

B. FRASE EN LA CURVA (capa cartográfica del hero)
- <text><textPath href="#curva" startOffset="X%"> con la frase repetida 2 veces para cubrir la curva.
- startOffset = −20 % + 40 % × p, donde p es el progreso de la portada (prompt 5). Sin bucle autónomo.
- 14 px, peso 600, letter-spacing .02em, color secundario con contraste ≥ 4,5:1 sobre lo que haya debajo; si
  pasa sobre la foto, añadir paint-order: stroke con trazo de 3 px del color de fondo.

RESTRICCIONES NEGATIVAS
No animar letras individualmente, no marquee, no desenfoque, no rotaciones, no animar títulos de sección
(decisión §14 de UX_UI_DESIGN).

ESCALA (tokens en src/index.css)
14 / 18 / 24 / 32 / 48 / 72 / 96 px; titulares 800 y −0,03em; texto 400, 18 px, line-height 1,55;
cifras tabulares (font-variant-numeric: tabular-nums) en fechas, coordenadas y códigos.

CRITERIOS DE ACEPTACIÓN
- [ ] Con letra al 200 % el barrido recalcula líneas y nada se recorta.
- [ ] La frase de la curva no recibe foco ni la anuncia el lector de pantalla.
```

## 7. Diseño responsive

```text
OBJETIVO
Revisar todas las páginas del portal en cuatro anchos y que cada una tenga una composición pensada, no una
columna estirada.

PUNTOS DE CONTROL
390×844 (móvil), 820×1180 (tableta), 1280×860 y 1440×1000 (escritorio); además 320 px de ancho y zoom 200 %
(WCAG 1.4.10 reflow: sin scroll horizontal).

REGLAS
- Contenedor máximo 1240 px con márgenes clamp(16px, 4vw, 48px).
- Composiciones asimétricas solo desde 1024 px; por debajo, columna única con el orden del DOM.
- Usar container queries (@container) en componentes que viven en anchos distintos (fila de lugar, ficha,
  formulario de consulta), no media queries globales.
- Imágenes con srcset (960/1280 existentes) y sizes reales; aspect-ratio fijado para evitar saltos (CLS < 0,1).
- Objetivos táctiles ≥ 44 px y separación ≥ 8 px entre ellos.
- Tipografía fluida con clamp() solo en titulares; el texto base queda en 18 px y respeta el control de tamaño
  de letra existente (no usar vw en texto de lectura).

CRITERIOS DE ACEPTACIÓN
- [ ] Capturas de cada página en los cuatro anchos, guardadas para revisión.
- [ ] 320 px y zoom 200 %: sin desplazamiento horizontal ni texto cortado.
- [ ] Lighthouse móvil: CLS < 0,1; LCP de la portada con la foto como candidato y preload.
```

## 8. Sistema visual integral

```text
OBJETIVO
Aplicar la paleta y el sistema aprobados a los tokens del portal, de modo que cambiar la paleta sea cambiar
variables, no componentes.

TOKENS (src/index.css, @theme de Tailwind 4) — por rol, no por color
--color-bg, --color-ink, --color-muted, --color-action, --color-on-action, --color-secondary,
--color-surface, --color-dark, --color-on-dark, --color-line, más los 4 de los estados públicos reales
(--state-pending "Pendiente de verificación", --state-confirmed "Problema confirmado", --state-cleanup
"En limpieza", --state-resolved "Limpieza verificada"), cada uno con contraste ≥ 3:1 sobre el fondo.
Más --color-control (borde de campos, radios y botones con borde: ≥ 3:1).
Valores — paleta aprobada "Guayacán" (ECOVISION_INTERACTION_DESIGN.md §5), con color-scheme: dark:
bg #13211D, ink #EEEBE2, muted #B3B9AE, line #2F453D (solo separadores), control #6F8279,
action #F48FB1 con on-action #13211D, secondary #F2C14E con on-secondary #13211D, surface #1D2F29,
dark #0B1512 con on-dark #EEEBE2; estados sobre fondo oscuro #E8B931 / #FF8A80 / #82B1FF / #7BD88F.
El mapa (src/map.ts) se mantiene claro dentro de su marco y sus marcadores usan la variante clara de los
estados: #9A6A00 / #B3261E / #1F5FA8 / #2E7D32.

REGLAS DEL SISTEMA
- Radios: 4 px controles, 2 px etiquetas, 0 en fotos. Sin sombras salvo el borde de 1 px.
- Etiquetas de estado = forma + color + texto (círculo vacío = pendiente, rombo = confirmado,
  medio círculo = en limpieza, círculo lleno = limpieza verificada).
- Énfasis tipográfico = bloque de color, nunca itálica sintética.
- Un solo lenguaje de movimiento: 200–240 ms en microinteracciones, 420 ms en aperturas, < 1 200 ms en
  la única coreografía (hero). Curvas: cubic-bezier(.2,.7,.2,1) para entrar, (.7,0,.2,1) para aperturas.

MIGRACIÓN
Sustituir los usos de --color-brand-* por los tokens de rol en un solo cambio; no dejar alias duplicados.
Actualizar UX_UI_DESIGN.md con la paleta elegida y sus contrastes medidos.

RESTRICCIONES NEGATIVAS
Sin colores fuera de los tokens, sin degradados. No oscurecer el mapa ni las fotos de evidencia. Usar
--color-line solo en separadores, nunca como borde de un control.

CRITERIOS DE ACEPTACIÓN
- [ ] grep de colores hex en src/ fuera de index.css = 0 (salvo el estilo del mapa, documentado).
- [ ] Tabla de contrastes medidos en el documento de diseño, todos ≥ 4,5:1 en texto.
- [ ] Tests, lint, build y e2e en verde; capturas antes/después de portada, mapa y reporte.
```
