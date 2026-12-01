# EcoVision: diseño de interacción a partir de la investigación

> Propuesta pendiente de aprobación. **No modifica el producto.** Parte de las cinco técnicas elegidas en
> `ANIMATION_SELECTION.md` (TABLE, HELLO, ALPINE, MANIFESTO y WEEKENDER) y de lo que ya está en producción
> (`UX_UI_DESIGN.md` §14 y §15). Los prototipos están en `prototypes/` (ver `VISUAL_PROTOTYPES.md`).

## 0. Restricciones que filtran todo

- Público de todas las edades, móviles modestos y datos limitados. Primero móvil, WCAG 2.2 AA y movimiento
  reducido en cada efecto.
- CSP estricta y recursos propios. Sin dependencias nuevas. Tipografía: **Work Sans variable**, la única con
  licencia en el repositorio.
- Fotos:
  - Hoy solo hay una con licencia: la calle de Castilla, de José David Román Ramírez, en CC BY 3.0.
  - Las fotos de evidencia de los reportes **no se alteran**: sin gris, duotono, desenfoque ni recorte que oculte
    contenido. Siempre debe poder verse la imagen completa.
- Decisiones vigentes de §15: tuteo, sin mayúsculas en etiquetas, sin flechas decorativas en botones, sin la
  jerga «punto crítico» en la parte ciudadana y sin cifras inventadas.

## 1. Hero principal: «La quebrada que nos une»

**Composición (escritorio, 12 columnas, asimétrica):**

- **Columnas 1 a 7:** antetítulo pequeño «Castilla · Medellín» y el titular en cuatro líneas a 72–96 px,
  peso 800, interletrado −0,03 em: «Si ves basura / en la calle, / cuéntaselo / al barrio.». La palabra
  «barrio» va en un bloque de color de acento, que es el énfasis por peso y color en lugar de la serif itálica
  de MANIFESTO. Debajo, las dos acciones (§2).
- **Columnas 8 a 12:** la foto de Castilla en vertical, a sangre por la derecha y más alta que el bloque de
  texto (rompe la rejilla hacia abajo). El crédito queda visible al pie: autor y licencia.
- **Capa cartográfica (ALPINE):** una curva SVG que nace en la foto, cruza por debajo del titular y sale por la
  izquierda, como el trazo de una quebrada en un plano. Sobre ella corre una frase en 14 px y peso 600: «la
  quebrada · la cuadra · el parque · la esquina · tu calle ·». Avanza con el scroll y sin bucle propio. Es
  decorativa (`aria-hidden`); el sentido ya está en el titular.
- **Coordenada discreta** en la esquina de la foto: «6,29° N · 75,57° O», aproximada, en cifras tabulares.
  Es el único guiño cartográfico añadido.

**Movimiento:**

- Al cargar, una sola vez, el titular entra con el barrido por líneas de MANIFESTO: un bloque de acento cubre
  cada línea y se retira. Cada línea dura 600 ms, con 90 ms de escalonado; todo termina antes de 1,2 s.
- La foto hace un recorte de apertura de `inset(0 0 100% 0)` a `inset(0)` en 700 ms. **No es una evidencia**,
  así que puede animarse.
- Con movimiento reducido no hay barrido ni apertura, y la frase de la curva queda quieta.

**Móvil (390 px):**

- La foto va arriba, a sangre y con 52 svh de alto.
- El titular se superpone 32 px sobre la foto, en una banda de papel con el borde superior recto.
- La curva cruza solo la foto.
- Las acciones van en columna, a ancho completo.

## 2. Botones

**Decisión del responsable (2026-11-25): «Sello + Apertura».** El Sello es la acción principal («Reportar»)
y la Apertura, la secundaria que abre una vista («Explorar el mapa», «Ver foto completa»). La navegación usa el
trazo. Con Guayacán, el Sello es rosado con texto oscuro y la Apertura, amarilla.

Base común:

- Alto mínimo de 52 px (área táctil ≥ 44 px), radio de 4 px: rectángulo, no píldora.
- Texto de 18 px y peso 650.
- Foco: anillo de 3 px en color tinta, desplazado 2 px. Nunca se quita el contorno.
- Movimiento solo en `transform`, `background-color` y `clip-path`. Con movimiento reducido, solo cambia el
  color.

| Botón | Técnica | Reposo | Hover y foco | Activo | Notas |
|---|---|---|---|---|---|
| **Principal «Reportar» (sello)** | WEEKENDER adaptado | Bloque sólido de acento, icono de cámara a la izquierda y texto blanco | La etiqueta sube y entra una copia idéntica desde abajo (220 ms, `cubic-bezier(.2,.7,.2,1)`), **una vez**. El fondo se oscurece un tono | Baja 1 px; sin sombra | El texto siempre se lee entero: en ningún instante hay menos de una etiqueta visible |
| **Secundario «Explorar el mapa» (apertura)** | TABLE | Enlace de texto con subrayado de 2 px | El subrayado crece hasta convertirse en fondo (de 2 px a 100 % del alto, 240 ms); el enlace se vuelve botón | El bloque se expande como apertura hasta el panel del mapa (420 ms) y el foco pasa al destino | Escape y «Cerrar» vuelven al origen. Ya existe con «Ampliar mapa» (§14) |
| **Navegación** | Trazo | Texto en tinta | Un trazo de 3 px se dibuja bajo el texto de izquierda a derecha (`scaleX` de 0 a 1, 200 ms) | — | La página actual lleva el trazo fijo y `aria-current="page"` |
| **Enlace en el texto** | — | Subrayado de 1 px con desplazamiento de 3 px | El subrayado pasa a 3 px y el texto cambia a acento | — | Visitado: misma forma; el subrayado nunca desaparece |
| **Botón con icono** | — | Cuadrado de 48 px, borde de 2 px e icono de 24 px | El icono se desplaza 2 px en su dirección semántica (ubicar: hacia abajo; cerrar: gira 90°) | Fondo de superficie | Siempre con nombre accesible. Los críticos («Mi ubicación») llevan además texto visible |

## 3. Secciones fotográficas

1. **Cuaderno de campo** (idea de FIELD NOTES, sin animación ligada al cursor).
   - Una foto ancla grande y dos menores, desalineadas en la rejilla. Cada una con su ficha: número de
     referencia, lugar, fecha, autor y licencia, en cifras tabulares.
   - El número enlaza al punto en el mapa.
   - Sirve para el barrio, el piloto y las jornadas de limpieza. **No se usa con evidencias.**
2. **Encuadre** (TABLE).
   - La foto aparece recortada en la tarjeta. Al pulsar «Ver completa», se abre en apertura a la vista completa
     con `object-fit: contain`.
   - Pensado para evidencias: el recorte es solo de presentación y la imagen completa está a un clic. Sin
     filtros.
3. **Antes y después** (ya está en producción). Se mantiene el comparador con control nativo.
4. **Color editorial** (BLOOM, opcional). Solo para fotos editoriales.
   - Color por defecto en táctil y con movimiento reducido.
   - El gris de reposo, solo con puntero fino.
   - No entra en la primera ronda.

## 4. Navegación y transiciones

- **Hilo de la quebrada** (ALPINE llevado a la página).
  - En el margen izquierdo de la portada, una línea SVG se dibuja con el scroll (`stroke-dashoffset` según el
    progreso) y une las secciones como paradas de un recorrido: «01 Reporta», «02 Lo revisamos», «03 Se limpia».
  - El scroll es nativo, sin desplazamientos forzados. Las paradas son títulos reales; el trazo, decorativo.
  - En móvil, la línea pasa a una barra fina bajo la cabecera.
- **Cambio de página.** Se mantiene la View Transitions API (§14). Se añade una **transición de elemento
  compartido** para el bloque que se pulsa en Ayudar y el título de su ficha (`view-transition-name`).
- **Reportar como conversación** (HELLO).
  - Cada paso es un `<fieldset>` cuyo `<legend>` es la pregunta, a 40 px: «¿Qué encontraste?», «¿Tienes una
    foto?», «¿Dónde está?», «¿Lo enviamos?».
  - Las opciones son fichas grandes (radios reales). Abajo, «Atrás», «Paso 2 de 4» y «Seguir».
  - La pregunta entra con el movimiento de línea de los títulos, no letra a letra.
- **Aparición gradual.** Solo los títulos de página (ya existe). **No** se anima la entrada de cada sección:
  §14 ya lo descartó por genérico.

## 5. Paletas (tres personalidades)

Contrastes medidos con la fórmula de WCAG 2.x. Los cuatro colores de estado se conservan, siempre junto a una
forma y un texto (§6, etiquetas), nunca solo el color.

### A. «Ladrillo y cal»: cálida, de barrio construido

Medellín es ladrillo a la vista y paredes encaladas. Es la más cercana y la menos «ecológica de catálogo».

| Rol | Hex | Uso |
|---|---|---|
| Cal (fondo) | `#F3EEE6` | Fondo |
| Tinta | `#231A14` | Texto (14,8:1) |
| Muted | `#5E5149` | Texto secundario (6,6:1) |
| Ladrillo (acción) | `#A8431C` | Botón principal con texto blanco (6,0:1); acento sobre cal (5,2:1) |
| Quebrada (secundario) | `#2E5B4F` | Enlaces y trazo cartográfico (6,7:1) |
| Revoque (superficie) | `#E8DCCB` | Bloques; tinta encima (12,6:1) |
| Teja (oscuro) | `#3A1E12` | Pie y bloques oscuros; blanco encima (15,3:1) |

### B. «Ladera al atardecer»: fría, institucional y clara

Azul profundo de la montaña a contraluz y amarillo de señal vial. Transmite servicio público fiable.

| Rol | Hex | Uso |
|---|---|---|
| Papel | `#F6F6F1` | Fondo |
| Tinta | `#101722` | Texto (16,6:1) |
| Muted | `#4A5463` | Texto secundario (7,1:1) |
| Ladera (acción) | `#1F3D66` | Botón principal con texto blanco (11,0:1) |
| Señal | `#F2C230` | **Solo como fondo** con tinta encima (10,7:1); nunca texto sobre papel (1,5:1) |
| Neblina | `#E3E8EF` | Superficies (tinta 14,6:1) |
| Noche | `#0F1E33` | Pie (blanco 16,7:1) |

### C. «Guayacán»: oscura, editorial y nocturna

Fondo verde casi negro con los rosados y amarillos de los guayacanes, el árbol de la ciudad. Tiene más
personalidad, pero exige revisar las fotos sobre fondo oscuro.

| Rol | Hex | Uso |
|---|---|---|
| Monte (fondo) | `#13211D` | Fondo |
| Hueso (texto) | `#EEEBE2` | Texto (13,9:1) |
| Muted | `#B3B9AE` | Secundario (8,3:1) |
| Guayacán rosado (acción) | `#F48FB1` | Botón principal con **texto oscuro** `#13211D` (7,5:1) |
| Guayacán amarillo | `#F2C14E` | Acento y trazo cartográfico (9,9:1) |
| Sotobosque | `#1D2F29` | Superficies (hueso 11,8:1) |

**Decisión del responsable (2026-11-25): «Guayacán».** Sustituye la recomendación inicial (A como principal).
Pendiente: el estilo de botón y qué técnicas pasan a producción.

**Lo que implica una paleta oscura:**

| Tema | Decisión propuesta |
|---|---|
| Bordes de controles (WCAG 1.4.11, ≥ 3:1) | `#2F453D` solo da 1,6:1. Se reserva para separadores decorativos y se añade **borde de control `#6F8279`**: 4,1:1 sobre el fondo y 3,5:1 sobre las superficies |
| Bloques oscuros (franja del 123 y pie) | `#0B1512` con texto hueso; el amarillo da 11,1:1 encima |
| Rosado sobre superficie | 6,3:1: vale para el botón principal dentro de tarjetas y paneles |
| Mapa | **Se mantiene claro** dentro de su marco: las calles se leen mejor y los sprites actuales son claros. Los marcadores del mapa usan la variante de estado para fondo claro (`#9A6A00`, `#B3261E`, `#1F5FA8`, `#2E7D32`), que da entre 3,5 y 4,8:1 sobre el suelo del mapa (`#DADFD6`) |
| Fotos | Sobre fondo oscuro ganan presencia. Las evidencias siguen sin filtros |
| `color-scheme: dark` | Hace que los controles nativos y las barras de desplazamiento sigan la paleta |
| Uso a pleno sol | La relación tinta/fondo es alta (13,9:1), pero una pantalla oscura refleja más. Se revisará en un teléfono real en exteriores antes de cerrar el sistema |

## 6. Componentes

| Componente | Propuesta |
|---|---|
| **Tipografía** | Work Sans variable en tres registros. **Titular:** 800, −0,03 em, con altura de línea de 0,95 en hero y 1,05 en títulos. **Texto:** 400 a 18 px y 1,55. **Ficha:** 600 a 14 px en cifras tabulares, para coordenadas, fechas y códigos. Escala 14 / 18 / 24 / 32 / 48 / 72 / 96. El énfasis va con un bloque de color, no con itálica sintética |
| **Navbar** | Se conserva la franja «¿Hay peligro? Llama al 123». Debajo, la marca a la izquierda, la navegación con trazo en el centro y el sello «Reportar» a la derecha. En móvil, la navegación pasa a un botón «Menú» que abre un panel desde él (NOCTURNE): diálogo con foco atrapado y Escape |
| **Cards editoriales** | **Nada de rejillas de tarjetas iguales.** Los lugares van en filas de lista con una banda izquierda del color y la forma del estado, el número de referencia, el título y una línea de contexto. La primera fila destacada es más alta y lleva foto. Al pulsar, la fila se abre a la ficha (elemento compartido) |
| **Formularios** | Pregunta como `<legend>` grande (HELLO). Opciones en fichas de 64 px con icono, que son radios reales con el foco en toda la ficha. Campos con etiqueta siempre visible encima y borde de 2 px; foco con el anillo común. El error va debajo del campo, con icono, texto y `aria-describedby` |
| **Menús** | Panel que nace del botón; enlaces de 24 px con la descripción debajo. Sin iconos decorativos |
| **Etiquetas de estado** | Rectángulo de radio 2 px con **forma, color y texto**, usando los estados públicos reales: círculo vacío («Pendiente de verificación»), rombo («Problema confirmado»), medio círculo («En limpieza») y círculo lleno («Limpieza verificada»). Sin mayúsculas |
| **Bloques fotográficos** | Cuaderno de campo o encuadre (§3). El crédito siempre visible bajo la foto, no al pasar el cursor |
| **Elementos de navegación** | Ruta de migas «Mapa del barrio / Castilla / Tejelo» y «Paso 2 de 4» en el reporte. El hilo de la quebrada en la portada |
| **Estados interactivos** | Ver tabla siguiente |

**Estados interactivos comunes:**

| Estado | Señal visual (nunca solo color) |
|---|---|
| Hover (solo con puntero fino) | Cambio de tono más el movimiento propio del componente |
| Foco (`:focus-visible`) | Anillo de 3 px en tinta desplazado 2 px; idéntico en todos los componentes |
| Activo | Desplazamiento de 1 px |
| Seleccionado | Borde de 3 px en acento más una marca de verificación |
| Deshabilitado | Opacidad 0,55, cursor `not-allowed` y el motivo en texto junto al control |
| Cargando | Texto «Enviando…», `aria-busy` y la etiqueta sustituida, no un spinner solo |
