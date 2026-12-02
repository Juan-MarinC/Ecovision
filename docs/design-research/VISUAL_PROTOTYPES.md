# Prototipos visuales

> Demostraciones aisladas de las técnicas elegidas en `ANIMATION_SELECTION.md`, con contenido de EcoVision.
> **No tocan el producto:** ningún archivo de `frontend/` ni de `backend/` se ha modificado.

## 1. Dónde verlos

| Qué | Dónde |
|---|---|
| Laboratorio (un solo HTML, sin dependencias) | `prototypes/ecovision-lab.html` y sus recursos en `prototypes/assets/` |
| Versión en vivo (artifact privado del responsable) | https://claude.ai/artifact/8XmZHBL5y2iQUs36tRTMGs |
| Capturas de verificación | `prototypes/screenshots/` |

**Abrirlo en local.** El archivo no lleva `<!doctype>` ni `<html>`, porque el artifact los añade al publicarse.
Abierto directamente desde disco funciona, pero el navegador lo pinta en modo de compatibilidad. Las capturas se
hicieron envolviéndolo en un documento HTML5 completo.

**Fuente en la versión publicada.** La copia publicada lleva la fuente embebida como `data:` URI, porque la CSP
del artifact no carga fuentes desde archivos propios. Es la única diferencia con el archivo del repositorio.

## 2. Qué compara

Arriba hay un selector de paleta («Ladrillo y cal», «Ladera al atardecer» y «Guayacán») que cambia todo el
laboratorio. Cada sección usa el mismo contenido en las tres paletas.

| Sección | Técnica (origen) | Qué probar |
|---|---|---|
| **Hero** «Si ves basura en la calle, cuéntaselo al barrio.» | Barrido por líneas (MANIFESTO), apertura de la foto y frase sobre la curva (ALPINE) | Al cargar, o con «Repetir animación del titular». Al bajar, la frase avanza por la curva |
| **Dos estilos de botones** | A · Sello (WEEKENDER adaptado) frente a B · Trazo y apertura (TABLE) | Hover y Tab sobre cada botón. En B, «Explorar el mapa» se abre hasta el panel; Escape o «Cerrar» vuelven al botón |
| Elementos comunes | Navegación con trazo, enlace en el texto, botones con icono y etiquetas de estado (forma, color y texto) | Hover y foco |
| **Galería** «Cuaderno de campo» | Ficha de campo (idea de FIELD NOTES, sin cursor) y encuadre de evidencia (TABLE) | «Ver foto completa» abre la imagen íntegra, sin filtros |
| **Transición editorial** «El hilo de la quebrada» | Trazo ligado al scroll (ALPINE llevado a la página) | Bajar y subir: la línea se dibuja y se deshace. En móvil es una barra |
| **Tipografía** «Una familia, tres registros» | Escala de Work Sans y reporte conversacional (HELLO) | «Seguir» y «Atrás»: la pregunta entra con movimiento de línea y recibe el foco |

## 3. Verificación realizada

Con Playwright 1.65 (el del proyecto) y Microsoft Edge del sistema; el navegador de Playwright no está
descargado. Script en el scratchpad de la sesión, no versionado.

| Prueba | Resultado |
|---|---|
| axe-core (`wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`) en 1440×1000 y 390×844 × 3 paletas | **0 violaciones** en las 6 combinaciones |
| Desbordamiento horizontal | 0 px en las 6 combinaciones |
| Errores de consola | 0 |
| Fuente Work Sans cargada | Sí |
| Apertura del mapa | Foco al título al abrir; Escape cierra, oculta el panel y devuelve el foco al botón |
| Foto completa | `<dialog>` abierto, `object-fit: contain`, `filter: none`; Escape cierra y devuelve el foco |
| Hilo de la quebrada | `stroke-dashoffset` 812 → 412 al bajar y vuelve a 812 al subir (reversible) |
| Reporte conversacional | «Paso 2 de 4» anunciado y foco en el `<legend>` de la nueva pregunta |
| Movimiento reducido | Capturas completas tomadas con `reducedMotion: 'reduce'`: todo el contenido es visible y quieto |

**Fallos encontrados y corregidos durante la verificación:**

1. `display: grid` anulaba el atributo `hidden`, de modo que el panel del mapa y los pasos ocultos del
   formulario seguían visibles. Se añadió `[hidden] { display: none !important; }`.
2. La frase de la curva se leía al revés: el trazo iba de derecha a izquierda. Se invirtió el sentido del
   trazo.
3. El titular no cabía en tres líneas a 96 px en la columna de 7/12. Se fijaron cuatro líneas, una por cada
   bloque del barrido, y se actualizó la especificación de los prompts.
4. En móvil, la curva cruzaba el antetítulo. Ahora se limita a la foto.

## 4. Capturas

En `prototypes/screenshots/`, en WebP (calidad 82). Desde el 2026-12-01 reemplazan a los PNG originales, que ocupaban 6,3 MB frente a 1,3 MB y siguen en el historial de git.

| Archivo | Muestra |
|---|---|
| `desktop-ladrillo-completa.webp`, `mobile-ladrillo-completa.webp` | Página completa en «Ladrillo y cal» (estado final) |
| `desktop-ladera-hero.webp`, `desktop-guayacan-hero.webp`, `mobile-ladera-hero.webp`, `mobile-guayacan-hero.webp` | Primer pantallazo en las otras dos paletas |
| `desktop-hero-barrido-380ms.webp` | El barrido del titular a mitad de recorrido |
| `desktop-botones-sello-hover-110ms.webp` | Sello en mitad del giro de la etiqueta |
| `desktop-botones-apertura-hover.webp`, `-200ms.webp`, `-abierta.webp` | Enlace convertido en botón, apertura en curso y panel abierto |
| `desktop-hilo-scroll.webp` | El hilo a medio dibujar |
| `desktop-hello-paso2.webp` | Segundo paso del reporte conversacional |

## 5. Limitaciones

- **Una sola foto con licencia.** La galería repite la de Castilla con tres encuadres, y la sección lo indica.
  No se han usado imágenes de The Prompts Factory ni de bancos de imágenes.
- **Sin serif con licencia.** El énfasis de MANIFESTO (serif itálica) se sustituye por un bloque de color.
- **El mapa del panel es una ilustración** (está rotulado así), no MapLibre ni datos reales. Sus marcadores
  amarillos y verdes tienen poco contraste sobre el fondo oscuro; habría que revisarlo si se lleva al producto.
- **Barra del laboratorio en móvil.** Ocupa unos 270 px porque lleva el selector de paleta. No forma parte de
  la propuesta y en las capturas móviles reduce lo que se ve del hero.
- **No probado:**
  - lector de pantalla real (NVDA o VoiceOver);
  - tacto real en un teléfono;
  - Safari y Firefox;
  - rendimiento en un móvil de gama baja;
  - zoom al 200 % y anchos de 320 px;
  - la versión publicada del artifact en su visor, que solo se publicó; la verificación se hizo sobre el
    archivo local.
- La animación de los botones depende del hover con puntero fino. En táctil solo se ve el cambio de color al
  pulsar, que es lo previsto.

## 6. Siguiente paso (requiere aprobación)

Paleta elegida el 2026-11-25: **«Guayacán»** (ver `ECOVISION_INTERACTION_DESIGN.md` §5). Ahora el
laboratorio la muestra por defecto. Botones elegidos el mismo día: **Sello + Apertura** (§2 de ese documento).
Queda por elegir qué técnicas pasan a producción.

Después se aplican los prompts de `ECOVISION_DESIGN_PROMPTS.md` uno a uno, empezando por el sistema visual (8)
y los botones (2).
