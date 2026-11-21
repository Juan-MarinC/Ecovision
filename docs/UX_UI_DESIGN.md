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
- **Tipografía (autoalojada, SIL OFL):** Fraunces variable para titulares (peso 600, eje SOFT al máximo: serif
  suave y cálida), interletrado -0,01 em; Atkinson Hyperlegible 400/700 y cursiva para el texto (diseñada para baja visión), 18 px de base.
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
