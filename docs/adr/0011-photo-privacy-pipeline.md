# ADR-0011 — Tubería de privacidad de fotografías

**Estado:** Aceptado con condiciones · **Fecha:** 2026-11-17

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Versión inicial |
| 2026-11-17 | **Aceptado con condiciones** | Decisión Q-3. (a) El reporte nuevo aparece de inmediato en el mapa como "Pendiente de verificación". (b) Las fotos no son públicas hasta que se moderan. (c) La ubicación pública puede ser aproximada. (d) Un reporte pendiente nunca cuenta ni se muestra como punto crítico confirmado. |

## Contexto
Las fotos pueden contener rostros, placas, fachadas y metadatos EXIF con coordenadas GPS. Los documentos exigen no exponer información sensible, pero también una capa pública de "reportes nuevos".

## Decisión
1. **Al recibir la foto:** verificación por bytes mágicos, límites de tamaño y píxeles, decodificación completa y **recodificación** (se descartan EXIF/XMP/ICC innecesarios). El original sin sanear **nunca se persiste**. Se calcula sha256 y pHash.
2. **Almacenamiento:** la versión saneada va a `media-private` con `moderation_status = PENDING`.
3. **Publicación:** solo después de que un moderador la apruebe se genera la derivada pública (redimensionada, WebP) en `media-public`. En el MVP, el moderador puede rechazarla o marcarla para desenfoque manual. El desenfoque asistido (detección de rostros y placas) llegará en una fase posterior.
4. **Reporte nuevo:** visible de inmediato como marcador amarillo "Pendiente de verificación", con ubicación aproximada y categoría, **sin foto** hasta su aprobación (aceptado, Q-3). Se distingue visualmente (color, icono y texto) de un punto crítico confirmado.
5. **Acceso del personal:** URL prefirmadas de corta duración.

## Alternativas consideradas
- **Publicar la foto al instante:** expone datos personales sin control. Rechazada.
- **Desenfoque automático obligatorio desde el MVP:** añade un modelo y su evaluación antes de tener datos. Pospuesta.

## Consecuencias
+ Cumplimiento razonable de la minimización de datos (Ley 1581/2012, pendiente de revisión legal).
− Carga de moderación. Hay que medirla en el piloto.
