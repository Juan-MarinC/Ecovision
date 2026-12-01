# EcoVision Medellín

## Documento de diseño UX/UI

**Versión:** 1.0\
**Alcance:** Portal ciudadano y panel administrativo.\
**Territorio piloto:** Tejelo, comuna 5 (Castilla), Medellín.

------------------------------------------------------------------------

## 1. Principios de diseño

La interfaz deberá cumplir cinco principios:

1.  **Simplicidad:** cada pantalla debe tener un propósito claro.
2.  **Accesibilidad:** debe poder utilizarse fácilmente por adultos
    mayores.
3.  **Claridad:** los estados, acciones y mensajes deben ser
    comprensibles.
4.  **Consistencia:** los botones, colores y elementos deben conservar
    el mismo comportamiento.
5.  **Adaptabilidad:** la experiencia debe funcionar en celulares,
    tabletas y computadores.

El principio rector será: **Simplicidad primero, tecnología detrás.**

## 2. Identidad visual

Se propone una identidad inspirada en la naturaleza, el territorio y la
tecnología.

### Paleta inicial

-   Verde oscuro: identidad ambiental y confianza.
-   Verde medio: acciones principales.
-   Verde claro: fondos y elementos secundarios.
-   Blanco: superficies y contenido.
-   Gris neutro: textos secundarios.
-   Rojo, amarillo y azul: estados de los reportes.

La interfaz no deberá depender exclusivamente del color para comunicar
información. Cada estado deberá contar también con texto, icono o
etiqueta.

### Estilo visual

-   Diseño limpio y contemporáneo.
-   Bordes ligeramente redondeados.
-   Iconografía sencilla.
-   Fotografías reales del entorno urbano.
-   Tipografía moderna y legible.
-   Espacios amplios entre elementos.
-   Animaciones discretas y funcionales.

## 3. Separación de experiencias

EcoVision tendrá dos experiencias claramente diferenciadas:

### Portal ciudadano

Pensado para reportar problemas, consultar el mapa y colaborar con la
comunidad. Debe ser directo, visual y sencillo.

### Panel administrativo

Pensado para moderadores y administradores. Permitirá gestionar
reportes, revisar evidencias, consultar información detallada y analizar
indicadores.

No se deben trasladar las herramientas complejas del panel
administrativo a la página principal ciudadana.

## 4. Portal ciudadano

### Pantalla 1. Inicio

La pantalla principal tendrá:

-   Logotipo de EcoVision.
-   Mensaje: "Entre todos podemos recuperar nuestros espacios".
-   Botón principal: "Reportar basura".
-   Botón secundario: "Ver mapa ambiental".
-   Botón secundario: "Ayudar a mi comunidad".
-   Resumen sencillo de actividad ambiental.
-   Acceso a consultar un reporte mediante su código.

No se mostrarán gráficos complejos ni estadísticas técnicas.

### Pantalla 2. Crear reporte

El formulario estará dividido en cuatro pasos.

#### Paso 1. Tipo de problema

Opciones iniciales:

-   Basura acumulada.
-   Escombros.
-   Muebles abandonados.
-   Otros residuos.

Las opciones deberán presentarse con texto e iconos comprensibles.

#### Paso 2. Fotografía

Acciones:

-   Tomar fotografía.
-   Seleccionar fotografía del dispositivo.
-   Ver una vista previa antes de enviar.

Se deberá explicar brevemente por qué se solicita la fotografía.

#### Paso 3. Ubicación

Acciones:

-   Detectar ubicación mediante GPS, previa autorización.
-   Mostrar la ubicación en un mapa.
-   Permitir corregir manualmente el punto.

Si el GPS no está disponible o el usuario no concede permiso, deberá
existir una alternativa manual.

#### Paso 4. Confirmación

Elementos:

-   Descripción opcional.
-   Resumen del reporte.
-   Botón "Enviar reporte".

Al finalizar se mostrará el código del reporte y una confirmación clara.
El usuario deberá poder guardar o copiar el código para consultar el
estado posteriormente.

### Pantalla 3. Mapa ambiental

Elementos:

-   Mapa interactivo.
-   Ubicación actual, solo si el ciudadano autoriza utilizarla.
-   Marcadores de reportes.
-   Filtros sencillos.
-   Selector de visualización en lista.
-   Acceso a información de cada punto.

Al seleccionar un reporte se abrirá una ficha con fotografía, barrio,
fecha, estado y acciones disponibles.

La alternativa de lista deberá ofrecer la misma información esencial que
el mapa.

### Pantalla 4. Detalle del reporte

Información:

-   Fotografía principal.
-   Ubicación pública aproximada cuando sea necesario proteger la
    privacidad.
-   Categoría.
-   Fecha de publicación.
-   Estado actual.
-   Historial de actualizaciones.
-   Confirmaciones ciudadanas.

Acciones:

-   "Sí, todavía está ahí".
-   "Creo que ya lo limpiaron".
-   "Agregar fotografía".

Las acciones de los ciudadanos aportarán evidencia, pero no modificarán
automáticamente el estado definitivo del reporte.

### Pantalla 5. Ayudar a mi comunidad

Se mostrarán reportes recientes o cercanos que necesitan verificación.

Cada reporte tendrá:

-   Fotografía.
-   Ubicación general.
-   Estado.
-   Fecha.
-   Acción sencilla para participar.

Se deberá evitar mostrar información personal del autor del reporte.

### Pantalla 6. Consultar un reporte

Permitirá ingresar el código entregado al momento de publicar un
reporte.

Se mostrará el estado actual y el historial público disponible, sin
exigir la creación de una cuenta.

## 5. Panel administrativo

### Pantalla 1. Dashboard

Indicadores:

-   Reportes recibidos.
-   Puntos críticos activos.
-   Reportes pendientes de verificación.
-   Intervenciones en curso.
-   Lugares recuperados.

También tendrá un mapa de actividad y un resumen de los reportes
recientes.

Los indicadores deberán incluir definiciones claras para evitar
interpretaciones incorrectas.

### Pantalla 2. Gestión de reportes

Tabla con:

-   Código.
-   Fecha.
-   Barrio.
-   Categoría.
-   Estado.
-   Nivel de prioridad.
-   Acciones.

Permitirá filtrar, consultar, verificar y gestionar reportes.

### Pantalla 3. Verificación

Permitirá consultar:

-   Fotografías.
-   Ubicación.
-   Confirmaciones ciudadanas.
-   Historial.
-   Resultados del análisis de IA, cuando esté disponible.

El administrador podrá aceptar, rechazar, marcar como duplicado o
solicitar información adicional.

Las decisiones administrativas deberán quedar registradas.

### Pantalla 4. Intervenciones

Permitirá registrar:

-   Acciones de limpieza.
-   Responsables u organizaciones.
-   Fechas.
-   Fotografías de evidencia anterior y posterior.
-   Observaciones.
-   Estado de la intervención.

### Pantalla 5. Analítica

Permitirá estudiar:

-   Actividad ambiental por barrio.
-   Distribución por comuna.
-   Categorías de residuos.
-   Evolución temporal.
-   Tiempo de resolución.
-   Reincidencia.
-   Participación ciudadana.

Las comparaciones entre territorios deberán considerar factores como
población, extensión y nivel de participación.

## 6. Navegación

### Navegación ciudadana

La navegación debe priorizar las tres acciones principales:

1.  Reportar.
2.  Consultar el mapa.
3.  Participar.

Las acciones secundarias, como consultar un reporte, deberán ser fáciles
de encontrar sin competir visualmente con las acciones principales.

### Navegación administrativa

El panel administrativo podrá utilizar una barra lateral con accesos a:

-   Dashboard.
-   Reportes.
-   Verificación.
-   Intervenciones.
-   Mapa.
-   Analítica.
-   Configuración.

La navegación deberá conservarse consistente entre pantallas.

## 7. Diseño adaptable

La experiencia se desarrollará bajo un enfoque mobile-first.

### En dispositivos móviles

-   Navegación sencilla.
-   Botones de fácil acceso.
-   Formularios verticales.
-   Mapa con controles mínimos.
-   Acciones principales visibles.
-   Evitar tablas administrativas demasiado anchas; utilizar vistas
    adaptadas cuando sea necesario.

### En computadores

-   Mayor espacio para mapas.
-   Paneles laterales.
-   Tablas y filtros administrativos.
-   Visualización de estadísticas.

## 8. Accesibilidad

-   Contraste WCAG 2.2 AA.
-   Textos legibles, con tamaño base recomendado de 16 a 18 píxeles.
-   Áreas táctiles amplias.
-   Etiquetas accesibles.
-   Navegación por teclado.
-   Compatibilidad con lectores de pantalla.
-   Mensajes de error explicativos.
-   Alternativas para cámara y GPS.
-   Posibilidad de aumentar el tamaño de la letra.
-   No depender únicamente del color para comunicar estados.
-   Evitar límites de tiempo innecesarios en los formularios.

## 9. Requisitos de interacción y confianza

-   Solicitar permisos de cámara y ubicación solo cuando sean
    necesarios.
-   Explicar para qué se utilizarán esos permisos.
-   Permitir cancelar o corregir antes de enviar.
-   Mostrar estados de carga y confirmaciones de envío.
-   Evitar pérdida de datos si ocurre un error recuperable.
-   Comunicar claramente cuándo un reporte está recibido, en revisión o
    confirmado.
-   No prometer que una entidad realizará una limpieza por el solo hecho
    de publicar un reporte.
-   Proteger datos personales y evitar exponer rostros, placas u otra
    información sensible en contenido público.

## 10. Criterios de aceptación del diseño

El diseño estará listo para implementación cuando:

-   Se hayan definido todas las pantallas principales.
-   Se hayan documentado los recorridos de usuario.
-   Se haya definido la navegación entre pantallas.
-   Se hayan definido los componentes reutilizables.
-   Se haya comprobado la experiencia móvil.
-   Se hayan contemplado las necesidades de accesibilidad.
-   Se haya separado claramente la experiencia ciudadana de la
    administrativa.
-   Se hayan especificado los estados de carga, error, vacío y éxito.
-   Se haya revisado el flujo de reporte con usuarios que representen
    distintos niveles de experiencia digital.

## 11. Recorrido prioritario

El recorrido más importante de toda la aplicación será:

**Abrir EcoVision → Reportar basura → Tomar fotografía → Confirmar
ubicación → Enviar.**

Este recorrido deberá ser rápido, comprensible y sin obstáculos
innecesarios. La meta de menos de un minuto es un objetivo de diseño que
deberá comprobarse mediante pruebas con usuarios reales.

## 12. Primera versión del sistema visual (2026-11-18)

Decisión del responsable sobre la exploración de `DESIGN_EXPLORATION.md`. Sustituye la identidad provisional.

- **Color:** verde bosque `#183D32` (marca y titulares), verde de acción `#2F5D46`, verde natural `#4F795B`,
  salvia `#B7C99B` y salvia clara `#EEF2E6` (superficies), fondo cal `#F6F7F4` (blanco frío, no crema) y texto
  asfalto `#1E2A2B`. Los únicos acentos son los cuatro colores de estado, siempre acompañados de texto.
  Contrastes medidos en `frontend/citizen-web/src/index.css`.
- **Tipografía:** sustituida en §13 por Work Sans (antes: Fraunces para titulares y Atkinson Hyperlegible para
  el texto). Se mantiene el texto base de 18 px.
- **Iconos:** juego SVG propio (`src/components/icons.tsx`), trazo de 1,75 px; sin emojis.
- **Tono claro y suave (ajuste del responsable):** cabecera blanca con el logo en bosque; el verde oscuro queda
  para la acción principal y los titulares, no para bloques de fondo. Secciones alternan blanco, cal y salvia clara.
- **Presentación (`/`):** composición editorial: titular y acciones sobre cal, con la foto real de una calle de
  Castilla al lado (debajo en móvil) y su crédito; titular «Una ciudad más limpia comienza en tu barrio.»; pasos;
  cronología de estados con sus colores; privacidad sobre salvia clara; avisos. Ancho completo (el resto de pantallas conserva la columna
  de móvil).
- **Mapa:** paleta del estilo «light» con más contraste y tono frío (manzanas y edificios más oscuros, bordes de
  calle marcados, nombres más oscuros) para que se distingan las calles; marcadores más grandes con borde blanco y
  halo; leyenda con nombres debajo del mapa; selector Mapa/Lista segmentado.
- **Reportar:** barra de progreso de 4 pasos con nombre (el texto «Paso N de 4» es el que se anuncia); tipos de
  problema como tarjetas con el icono en un mosaico.
- **Inicio (`/inicio`):** reporte destacado y dos enlaces con una línea de explicación. La consulta por código también está en la portada. La
  cobertura como texto con icono, sin caja de aviso.
- **Fichas y listas:** tarjetas con franja del color de estado (el estado también va escrito); en la ficha y en la
  consulta de un reporte, el estado actual destacado arriba y el historial como línea de tiempo.
- **Texto:** sin puntos medios para unir datos; frases completas («Tejelo, actualizado el…»).
- **Panel administrativo:** paleta, marca y fuentes compartidas con el portal. Cabecera clara, indicadores con su definición y tabla de reportes con desplazamiento horizontal en pantallas estrechas.
- **Pendiente:** historias de recuperación con antes y después
  reales (requiere un endpoint público) y más fotografía propia del barrio.

## 13. Diseño vigente del portal y del panel (2026-11-21)

El responsable eligió la dirección de servicio público digital, minimalista y sobria. Esta revisión actualiza la tipografía, los controles y la distribución descritos en el apartado 12.

- **Tipografía.** Work Sans variable, alojada con cada aplicación. El portal conserva el texto base de 18 px y los tres ajustes de tamaño.
- **Portada.** El título nombra el servicio y el barrio. El primer bloque reúne el reporte, el mapa y la consulta por código. La fotografía de Castilla acompaña la consulta e identifica lugar y autor.
- **Controles.** El botón verde inicia un reporte. El botón con borde abre el mapa y el enlace de consulta lleva al formulario. El campo de código conserva su etiqueta cuando el usuario empieza a escribir.
- **Distribución.** En escritorio, los filtros quedan al lado del mapa. En móvil se sitúan encima. El formulario de consulta adapta sus controles al ancho disponible en cada pantalla.
- **Referencias.** La prioridad de las acciones toma como referencia los [botones de GOV.UK](https://design-system.service.gov.uk/components/button/). Para los filtros se estudió el [panel de Calcite](https://developers.arcgis.com/calcite-design-system/components/shell-panel/). El formulario sigue el patrón de [consultas de contenedor de Tailwind](https://tailwindcss.com/docs/responsive-design). La [familia Work Sans](https://fontsource.org/fonts/work-sans) se distribuye bajo SIL OFL.

## 14. Movimiento del portal (2026-11-23)

Aplica la propuesta de `MOTION_RESEARCH.md` §7, aprobada por el responsable. Todo es implementación propia y sin
dependencias nuevas. Con `prefers-reduced-motion` se muestra el estado final, sin animación.

- **Títulos.** El de cada pantalla sube desde su línea base al aparecer (0,65 s), con el foco puesto sin
  desplazar la página. Los títulos de sección no se animan (§15): una entrada animada en cada sección es el
  patrón genérico y además los dejaba recortados fuera de la vista.
- **Cambio de pantalla.** Transición nativa con la View Transitions API: la vista anterior se desvanece en 0,14 s
  y la nueva sube en 0,28 s. La cabecera queda fija. Sin soporte, el cambio es directo.
- **Portada: «El barrio se cuida entre vecinos».** Un papel con el texto se abre con borde orgánico al hacer
  scroll y deja ver la calle de Castilla. El recorrido es de 230 svh, con una escena fija de 100 svh.
  - **Cálculo:** ruido con semilla, contornos por marching squares y `clip-path: path(evenodd)` (`src/dissolve.ts`,
    con tests).
  - **Comportamiento:** solo se recalcula al hacer scroll y mientras la sección está en pantalla, con menos de
    0,5 ms por fotograma medido. Es reversible y no se reproduce solo.
  - **Alternativas:** sin `path()`, barrido recto; con movimiento reducido, texto y foto en el flujo normal.
- **Mapa.** El botón «Ampliar mapa» abre el mismo marco a pantalla completa con una transición de vista
  (0,42 s). El foco pasa al botón de cierre, Escape cierra y el foco vuelve. MapLibre sigue el tamaño del marco.
  En móvil los filtros se pliegan en un acordeón «Filtros»; en escritorio siempre están abiertos.
- **Ficha del lugar.** Si una limpieza tiene foto de antes y de después, se muestran en un comparador. Un control
  deslizante nativo cubre la imagen: se arrastra o se mueve con las flechas, y el foco se dibuja en el marco.
- **Interacciones de estado sin transición.** Los botones que se habilitan y el conmutador Mapa/Lista cambian
  de color al instante: un fundido dejaría por un momento texto blanco sobre fondo claro.
- **Pendiente.** Historias de recuperación en capítulos (requieren un endpoint público) y aplicar el sistema al
  panel (`admin-web`).

## 15. Rediseño editorial del portal (2026-11-23)

Decisión del responsable: rehacer todo el portal ciudadano (distribución, botones, textos y estilo) con dirección
**editorial de barrio** y textos **cercanos y directos** (tuteo, frases cortas, verbos de acción). Sustituye la
distribución de §13 y conserva el movimiento de §14. El panel (`admin-web`) queda para otra ronda.

- **Paleta (código de colores de las canecas en Colombia).**
  - Papel `#F6F7F4` de fondo, tinta `#1B211E` y verde caneca `#1E6B3C` para la acción principal.
  - Hoja `#E4EFE1` para superficies, bosque `#14301F` para titulares y bloques oscuros, y andén `#D5D9D2` para
    separadores.
  - Los cuatro colores de estado son los únicos acentos.
  - Contrastes medidos: tinta sobre papel 15,2:1; muted 6,9:1; blanco sobre verde caneca 6,5:1.
- **Tipografía.** Una sola familia, Work Sans variable. Los titulares van a 780–820 con interletrado apretado,
  como titular de periódico de barrio, y el texto a 18 px. Sin mayúsculas en etiquetas, sin puntos medios y sin
  flechas en los botones.
- **Estructura común.**
  - Una franja útil arriba con «¿Hay peligro? Llama al 123» y el tamaño de letra.
  - Una cabecera con la marca, la navegación (Mapa del barrio, Ayudar, Mi reporte) y el botón «Reportar»
    siempre visible. En móvil, la navegación va en su propia fila.
  - Un pie oscuro con el propósito, los créditos y las licencias.
- **Portada.**
  - Titular grande: «Si ves basura en la calle, cuéntaselo al barrio.», con las dos acciones.
  - Un lateral con cifras reales, o con dónde funciona el piloto si todas están en cero.
  - La disolución hacia la foto de Castilla (§14) y «Reportar toma un minuto» en tres pasos numerados (son una
    secuencia).
  - «¿Y después qué pasa?» como capítulos.
  - La consulta por código junto a «Tus datos, cuidados», y un cierre que lleva a todo lo que se puede hacer.
- **Capítulos de estados (técnica de CHAPTER, MOTION_RESEARCH §4.4, implementación propia).**
  - Una barra por estado; la del estado actual se llena con el tiempo activo, 6 s por estado.
  - Avanza solo mientras está en pantalla y con la pestaña visible.
  - Se detiene con el cursor o el foco dentro y con el botón Pausar (WCAG 2.2.2).
  - Las flechas, «Anterior», «Siguiente» y las barras navegan.
  - Con movimiento reducido no avanza sola.
- **Inicio (`/inicio`).** Filas grandes con icono y una línea de explicación; la primera, la acción principal.
  Debajo, la consulta por código.
- **Mi reporte (`/consultar`).** Ruta nueva con la consulta por código y qué hacer si se perdió el código.
- **Reportar.**
  - Barra de cuatro pasos con nombre y una entradilla bajo cada título.
  - Los tipos de residuo como lista de opciones grandes.
  - Botones agrupados al final de cada paso.
  - El código final, grande y fácil de copiar.
  - Los botones para mover el punto se pliegan en «¿Te cuesta arrastrar?».
- **Mapa.**
  - Título «Mapa del barrio» y una entradilla sobre la ubicación aproximada.
  - Conmutador Mapa/Lista.
  - El estado se filtra con chips, que son radios reales, y el tipo de residuo con un desplegable.
  - «Quitar filtros», y los filtros plegados en móvil.
- **Fichas.**
  - Título con el lugar y la fecha en la entradilla, y una franja «Cómo está ahora» con el color del estado.
  - Datos, «Lo que dicen los vecinos», limpiezas con el comparador de antes y después, y «Qué ha pasado» como
    línea de tiempo.
  - El panel «¿Pasaste por aquí hace poco?».
- **Técnicas tomadas de los prompts leídos (MOTION_RESEARCH §4.5).**
  - El estado como función del progreso, en la disolución y en los capítulos.
  - Extremos forzados.
  - Pausa fuera de pantalla.
  - Alternativa con movimiento reducido.
  - Matriz de verificación en 390×844 y 1280×860.


## 16. Identidad «Guayacán» y técnicas de interacción (2026-11-25)

Decisiones del responsable tras `docs/design-research/`: paleta **Guayacán**, botones **Sello + Apertura** y las
cinco técnicas de `ANIMATION_SELECTION.md`. Sustituye la paleta de §15 y conserva su distribución y textos.
Implementación propia, sin dependencias nuevas; con `prefers-reduced-motion` todo queda en su estado final.

- **Paleta (tokens por rol en `src/index.css`).**
  - Fondo monte `#13211D`, texto hueso `#EEEBE2` (13,9:1), muted `#B3B9AE` (8,3:1).
  - Acción guayacán rosado `#F48FB1` con texto `#13211D` (7,5:1); secundario y enlaces en guayacán amarillo
    `#F2C14E` (9,9:1).
  - Superficie `#1D2F29`, franja y pie `#0B1512`, separadores `#2F453D` (solo decorativos) y **borde de control
    `#6F8279`** (4,1:1; 3,5:1 sobre superficie).
  - Estados sobre la interfaz: `#E8B931`, `#FF8A80`, `#82B1FF`, `#7BD88F`. El mapa y su leyenda **siguen claros**
    y usan la variante clara (`status.ts`, `MAP_STATUS_COLORS`).
  - Foco: anillo hueso de 3 px en todo el portal.
- **Botones.**
  - **Sello** (principal): bloque rosado; con cursor fino o foco la etiqueta sube y su copia ocupa su lugar
    (220 ms, una vez). La copia es un `text-shadow`, así que no se duplica el texto en el DOM.
  - **Apertura** (secundario): el trazo amarillo crece hasta ser fondo (240 ms). A ancho completo lleva borde de
    control.
  - **Trazo** en la navegación: línea de 3 px bajo el enlace; la página actual la lleva fija.
  - Radio de 4 px en controles; sin sombras.
- **Portada.**
  - Titular con barrido por líneas (MANIFESTO): un bloque rosado cubre cada línea y se retira; 0,6 s por línea con
    90 ms de escalonado, una vez por carga de página. «barrio.» va en bloque rosado.
  - Frase sobre la curva (ALPINE, `HeroTrail.tsx`): decorativa (`aria-hidden`), avanza con el scroll y solo se
    recalcula mientras se ve.
  - No se añadió la foto al hero: la disolución de §14, justo debajo, ya muestra la única foto con licencia.
- **Reportar como conversación (HELLO).** Cada paso se titula con su pregunta a tamaño grande: «¿Qué
  encontraste?», «¿Tienes una foto?», «¿Dónde está?», «¿Lo enviamos?».
- **Foto completa (TABLE, `PhotoViewer.tsx`).** En la ficha, las fotos de los vecinos se recortan en la
  miniatura y «Ver foto completa» abre un `<dialog>` con la imagen íntegra (`object-fit: contain`, sin filtros).
  El diálogo se abre como apertura desde el botón (420 ms), Escape lo cierra y el foco vuelve al botón.
- **Pendiente.** El icono de la marca (`public/icon.svg`) sigue verde; el panel (`admin-web`) no cambia en esta
  ronda; falta revisar el portal en un teléfono real a pleno sol.
