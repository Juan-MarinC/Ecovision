# Exploración de diseño visual — EcoVision Medellín

> **Actualización (2026-11-21).** La dirección vigente es la de servicio público digital descrita en `UX_UI_DESIGN.md` §13.
>
> **Estado (2026-11-18): dirección §7 aprobada por el responsable y aplicada al portal ciudadano** (ver
> `UX_UI_DESIGN.md` §12). Se descartó usar el naranja como acento. Fotos: solo la calle de Castilla (CC BY 3.0);
> el resto de candidatas se descartó (una con placa de vehículo visible y otra con rostros de menores).
> Ajustes posteriores del responsable: paleta más clara y suave, y **Fraunces** (serif suave) en lugar de
> Schibsted Grotesk para los titulares, elegida entre cuatro opciones comparadas.
> Recoge lo evaluado con el responsable para decidir la dirección visual. Las decisiones finales
> se registrarán en `UX_UI_DESIGN.md` (y en un ADR si cambian tipografías o recursos externos).

## 1. Diagnóstico de la web actual: por qué «se ve hecha con IA»

Revisada con la guía `frontend-design`:

- **Emojis como iconos** (📷 📍 🔎 🗺️ 🤝): la señal más evidente.
- **Tarjetas idénticas**: mismo borde, mismo redondeado y misma sombra en todo.
- **Textos unidos con puntos medios** («Piloto en el barrio Tejelo · Comuna 5 · Medellín», «Tejelo · 18/11/2026»).
- **Degradado verde genérico** en el hero y verde por defecto de Tailwind.
- **Fuente del sistema**, todo centrado o apilado a ancho completo.
- **Ninguna imagen real** del barrio.
- **Mapa con poco contraste**: el estilo «light» de Protomaps pinta calles blancas sobre un fondo casi blanco;
  no se distinguen las calles de las manzanas. Se puede corregir ajustando la paleta del estilo (terreno algo más
  oscuro, borde de las calles más marcado, etiquetas con más contraste) sin descargar nada.

## 2. Referencia A — prompt «Hero con vídeo de fondo» (plantilla de herramienta IA)

Es la plantilla de un producto SaaS de IA («Logoipsum», «Transform Data Quickly», caja de chat con créditos y
«Powered by GPT-4o»). Su calidad está en la ejecución, no en el contenido.

**No tomar:**
- Vídeo de fondo desde una URL externa: no tenemos derechos sobre él, rompe la CSP, filtra la IP de cada visitante
  a un tercero y gasta datos móviles. Si algún día hay vídeo: propio del barrio, autoalojado, sin reproducción
  automática con «ahorro de datos» y estático con `prefers-reduced-motion`.
- Cuatro tipografías (la guía pide una o dos) y cargarlas desde Google Fonts (privacidad): autoalojadas.
- Medidas fijas de escritorio (80 px, 120 px, 542 px): nuestra web es primero móvil y permite agrandar la letra.
- Vidrio translúcido sobre vídeo y botón verde claro con texto blanco: contraste insuficiente (WCAG).
- Menú con desplegable e insignia «New / Discover what's possible»: adornos de plantilla.

**Sí tomar:**
- Titular con carácter, grande y con interletrado ajustado, contrastado con una tipografía de texto muy legible.
- El producto real como protagonista del hero (allí, la caja de preguntas; aquí, el mapa real de Tejelo o la acción de reportar).
- Fondo claro y neutro con mucho aire.
- Un solo momento de movimiento bien pensado.

## 3. Referencia B — «Protect Earth» (Dribbble)

| Funciona | Adaptar | No encaja |
|---|---|---|
| Titulares grandes en minúsculas y frases cortas | Bloques que alternan fondo verde oscuro y claro para separar secciones | Ilustración de campo idílico: EcoVision es urbano (laderas y calles de Medellín) |
| Fotos de personas haciendo algo concreto (voluntariado) | Sección «historias de cambio» → nuestras **historias de recuperación** con antes y después reales | Franja de logos de aliados: no tenemos aliados; sería falso |
| Iconos lineales finos y coherentes | Gráfico de barras 3D → solo si hay datos reales | Cifras infladas (3,6 M, 2 M): no inventamos datos |
| | | Muchas tarjetas redondeadas iguales (el «kit SaaS») |

## 4. Referencia C — «Pachama»

| Funciona | Adaptar | No encaja |
|---|---|---|
| Composición editorial: titular a la izquierda, texto y botones a la derecha | Foto aérea a sangre completa → **una foto real de Castilla o Tejelo** (ladera, calles, quebrada) | Fondo crema (#FDFBEF): es el tono típico de diseño generado; mejor un blanco frío |
| Una sola foto grande y potente en vez de muchas | | Titular condensado en MAYÚSCULAS: menos legible para adultos mayores |
| Pocos elementos y mucha jerarquía | | Botones en mayúsculas con tipografía monoespaciada: señal de plantilla y menos legibles |

## 5. Referencia D — proyecto en Behance «Pro-Enviro Website Redesign»

Rediseño de la web de una ONG ambiental eslovaca (Seva Honchariuk, octubre de 2026). Revisado en el navegador
integrado (la descarga directa devuelve 403). Paleta tomada de la naturaleza: Forest (verde muy oscuro), Leaf,
Moss, Mint, Cream y Stone; Lato Bold para titulares y Poppins para texto; hero con una foto de montaña a contraluz
y texto blanco encima; botones en forma de píldora verde; franja oscura con cifras; «proyectos recientes» con una
foto grande y una lista al lado. Entre sus herramientas declara Claude y Leonardo AI, así que parte de las
imágenes puede ser generada.

| Funciona | Adaptar | No encaja |
|---|---|---|
| **El método**: cada decisión responde a un problema real del cliente («Lo que les dolía / Lo que construí») | Aplicarlo a EcoVision: cada sección de la web debe responder a una necesidad del vecino (reportar, saber qué pasó, ayudar) | Fondo crema y lavados de degradado verde: los dos tonos típicos de diseño generado |
| Paleta con nombres sacados de la naturaleza y un solo verde vivo para la acción principal | Nombres propios del lugar para nuestra paleta | Una palabra del titular resaltada en verde: es la señal tipográfica de plantilla más común |
| Foto grande y real en el hero, con texto encima y buen contraste | Foto real de Castilla o Tejelo con capa oscura para que el texto blanco cumpla WCAG | Poppins: elección por defecto; muchas tarjetas redondeadas iguales; flecha «→» en los enlaces |
| «Proyectos recientes»: una foto grande y una lista corta al lado, en vez de una cuadrícula de tarjetas | Base de nuestras **historias de recuperación** (una historia destacada con antes y después, y una lista breve) | Imágenes posiblemente generadas por IA: aquí deben ser fotos reales |
| Estructura clara: pocas secciones y cada una con una sola tarea | La misma disciplina para la landing | |

## 6. Referencia E — prompt «Rediseño visual y experiencia de usuario» del responsable

Encaja en casi todo con el proyecto (primero móvil, WCAG 2.2 AA, reporte sin registro, portal y panel separados,
IA en segundo plano, mapa funcional con lista equivalente, no inventar datos). Puntos a ajustar:

| Del prompt | Ajuste propuesto | Motivo |
|---|---|---|
| Marfil #F2EFE5 como fondo | Blanco frío tipo cal (≈ #F6F7F4) | El marfil está a un paso del crema típico de IA (#F4F1EA) |
| Naranja cálido #E5A34B como acento | No usarlo como acento general, o solo en un elemento muy concreto | Choca con los colores de estado (amarillo «pendiente», rojo «confirmado») y se confundiría con ellos; está cerca del acento terracota típico de IA |
| Verdes bosque #183D32, natural #4F795B, salvia #B7C99B | **Conservarlos** como base de marca | Tienen identidad ambiental y buen contraste (el bosque sobre blanco supera 7:1) |
| Manrope o DM Sans + Inter | Schibsted Grotesk (titulares) + Atkinson Hyperlegible (texto) | Manrope, DM Sans e Inter son las elecciones por defecto que hacen que todo se parezca; Atkinson está diseñada para baja visión y encaja con el público |
| Botón «Reportar un punto crítico» | «Reportar basura» | En la interfaz ciudadana no se usa «punto crítico» (decisión Q-1) |
| Indicadores con datos ficticios marcados | Cifras reales de `/summary` y ocultarlas si son cero | Unas cifras inventadas en una web pública confunden aunque lleven nota; ya hay datos reales |
| «Barrios participantes» | Omitir hasta que haya más de uno | Hoy solo Tejelo (Q-4) |
| Búsqueda por barrio o comuna en el mapa | Viable (los territorios ya están en la BD) | La búsqueda por dirección (Q-16) sigue fuera del MVP |
| Panel lateral con reportes recientes y detalle | Viable en escritorio; en móvil, la vista en lista | La API ya ofrece mapa, lista y fichas |
| Historias de recuperación con antes y después | **Viable con datos reales**: lugares en «Limpieza verificada» con fotos aprobadas | Sin datos todavía: estado vacío honesto, nunca fotos inventadas |
| Fotografías reales de Medellín | Fotos propias del responsable, o de Wikimedia Commons con licencia libre y atribución | No usar fotos de bancos genéricos ni de la web sin licencia; evitar rostros reconocibles sin consentimiento |
| Política de privacidad y términos en el footer | Enlaces a páginas «en preparación» | Los textos dependen de la revisión legal (T-1.15, puerta G4) |
| Acceso administrativo en el navbar | Solo en el footer, discreto | No debe competir con las acciones ciudadanas |

## 7. Dirección propuesta (síntesis)

- **Idea central:** «Una ciudad más limpia empieza en tu barrio»: el barrio real (sus calles, su ladera, su mapa)
  es el protagonista; la tecnología no se ve.
- **Color:** verde bosque #183D32 (marca y texto de titulares), verde natural #4F795B, salvia #B7C99B (superficies
  suaves), blanco cal ≈ #F6F7F4 (fondo), texto ≈ #1E2A2B; los **cuatro colores de estado** (amarillo, rojo, azul,
  verde) como únicos acentos, porque ya significan algo en toda la plataforma.
- **Tipografía (dos familias, licencia libre, autoalojadas):** Schibsted Grotesk para titulares, en minúsculas y
  con interletrado ajustado; Atkinson Hyperlegible para el texto, a 18 px de base.
- **Imagen:** una foto real y grande en el hero (composición editorial al estilo Pachama, adaptada a móvil); fotos
  de antes y después reales en las historias de recuperación.
- **Iconos:** SVG lineales propios y coherentes; sin emojis.
- **Estructura:** menos tarjetas; secciones que alternan fondos (bosque, cal, salvia) para separar sin bordes;
  redondeado distinto según jerarquía, no uno solo para todo.
- **Mapa:** paleta del mapa base con más contraste (calles con borde, terreno algo más oscuro) y marcadores con
  borde blanco.
- **Movimiento:** uno solo, orquestado (por ejemplo, los lugares apareciendo en el mapa del hero al cargar), y
  ninguno con `prefers-reduced-motion`.

## 8. Pendiente del responsable

1. Aprobar o ajustar la dirección (paleta, tipografías, estructura).
2. Permiso para descargar las dos tipografías (licencia SIL OFL).
3. Fotos propias de Tejelo y Castilla (calles, ladera, antes y después de una limpieza), o autorización para buscar
   fotos con licencia libre en Wikimedia Commons.

## 9. Referencia F — skill «landing-builder» (framework F.R.A.M.E.)

Plantilla de director creativo para landings de producto con vídeo en el hero: genera identidad de marca, copy
(incluye testimonios y precios), prompts de imagen con IA (frames inicial y final), un vídeo de transición generado
con IA en bucle ida y vuelta, y un prompt para Claude Design. Evaluada el 2026-11-21.

| Funciona | Adaptar | No encaja |
|---|---|---|
| Hero con un único movimiento lento, cámara fija y transiciones suaves (coincide con §7) | Vídeo **real** de una calle de Tejelo/Castilla (5–7 s, trípode, sin rostros ni placas), autoalojado en `public/`, con la foto actual como `poster`; sin reproducción con `prefers-reduced-motion` ni con ahorro de datos (`navigator.connection.saveData`). La CSP actual (`default-src 'self'`) ya lo permite | Imágenes y vídeo generados con IA presentados como el barrio: contradice «fotos reales» y engañaría en una web pública |
| Bucle ida y vuelta sin corte | Hacerlo en el propio MP4 con ffmpeg (`reverse` + `concat`) y `loop muted playsinline`; `playbackRate` negativo no funciona en Chrome | Prompt para Claude Design: la web ya existe en React/Tailwind; se implementaría aquí directamente |
| Sección «problema» breve y editorial antes de la solución | Dos o tres líneas sobre la basura en el espacio público del barrio, sin cifras inventadas | Identidad de marca nueva: ya está aprobada (§7 y `index.css`) |
| Animación ligada al scroll | Solo en la línea de tiempo «Qué pasa después de reportar», y ninguna con `prefers-reduced-motion` | Testimonios de relleno y sección de precios: serían falsos (el servicio es gratuito y no hay testimonios reales); su lugar lo ocupan las historias de recuperación con datos reales |
| | | Referencias de estilo (Apple, Linear, Arc…) y paralaje/partículas: estética SaaS, el «AI slop» que se quiere evitar |

## 10. Referencias aplicadas al piloto de Tejelo (2026-11-21)

| Referencia | Qué observamos | Cómo se aplica en EcoVision |
|---|---|---|
| [FixMyStreet](https://www.fixmystreet.com/) | Desde la portada se puede empezar un reporte con una foto o indicar el lugar. | El botón «Reportar basura» abre el flujo directamente. Quien regresa con un código puede consultarlo en la misma portada. |
| [Mapa del Centro, de Universo Centro](https://www.centrodemedellin.co/Quees.aspx) | El proyecto cuenta historias de lugares concretos de Medellín con mapas, fotografías y relatos. | El pie de foto identifica Castilla y enlaza al original. El texto sitúa el piloto en Tejelo sin atribuir la calle fotografiada a ese barrio. |
| [TrashOut](https://www.trashout.ngo/) | Explica cómo se pasa de una foto del problema al seguimiento de su limpieza. | La cronología distingue la limpieza comunicada de la verificada. Los vecinos pueden aportar evidencia y consultar el estado con un código. |

La fotografía, las fuentes y los iconos se sirven desde el proyecto. Los enlaces de referencia son para el equipo de diseño.
