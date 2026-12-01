# ADR-0011 — Tubería de privacidad de fotografías

**Estado:** Aceptado con condiciones · **Fecha:** 2026-11-17

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Versión inicial |
| 2026-11-17 | **Aceptado con condiciones** | Decisión Q-3. (a) El reporte nuevo aparece de inmediato en el mapa como "Pendiente de verificación". (b) Las fotos no son públicas hasta que se moderan. (c) La ubicación pública puede ser aproximada. (d) Un reporte pendiente nunca cuenta ni se muestra como punto crítico confirmado. |
| 2026-11-26 | Implementado el desenfoque manual | Ver «Desenfoque manual» más abajo. |
| 2026-12-01 | Corrección de seguridad | Volver a publicar conserva las zonas ya borradas (suma de zonas, migración 0014). |
| 2026-12-01 | Corrección de seguridad | Versiones públicas anteriores a 0014: la migración 0015 rellena sus zonas desde la última aprobación auditada (`blur_regions_applied` o, antes, `blur_regions`). Si aun así no constan (NULL), la app falla cerrado: no se republica; retirarla sigue siendo posible. |

## Contexto
Las fotos pueden contener rostros, placas, fachadas y metadatos EXIF con coordenadas GPS. Los documentos exigen no exponer información sensible, pero también una capa pública de "reportes nuevos".

## Decisión
1. **Al recibir la foto:** verificación por bytes mágicos, límites de tamaño y píxeles, decodificación completa y **recodificación** (se descartan EXIF/XMP/ICC innecesarios). El original sin sanear **nunca se persiste**. Se calcula sha256 y pHash.
2. **Almacenamiento:** la versión saneada va a `media-private` con `moderation_status = PENDING`.
3. **Publicación:** solo después de que un moderador la apruebe se genera la derivada pública (redimensionada, WebP) en `media-public`. En el MVP, el moderador puede rechazarla o marcarla para desenfoque manual. El desenfoque asistido (detección de rostros y placas) llegará en una fase posterior.
4. **Reporte nuevo:** visible de inmediato como marcador amarillo "Pendiente de verificación", con ubicación aproximada y categoría, **sin foto** hasta su aprobación (aceptado, Q-3). Se distingue visualmente (color, icono y texto) de un punto crítico confirmado.
5. **Acceso del personal:** URL prefirmadas de corta duración.

## Desenfoque manual (implementado el 2026-11-26)
- El moderador marca zonas rectangulares sobre la foto privada (`blur_regions`, en fracciones 0-1 de la foto saneada; máximo 20 **[H]**) al aprobarla. Se pueden marcar arrastrando, tocando dos esquinas o con el teclado (WCAG 2.5.7 y 2.1.1).
- El servidor borra cada zona **en la derivada pública**, a resolución completa y antes de reducirla: la zona se reduce a 6 píxeles promedio en su lado mayor y se suaviza. Un desenfoque gaussiano suave no se usa porque a veces se puede revertir; con 6 promedios no queda información de un rostro ni de una placa.
- El original saneado en `media-private` **no se modifica**: sigue siendo la evidencia que ve el personal autorizado.
- **Volver a publicar:** aprobar de nuevo una foto ya publicada, con zonas, genera una derivada nueva y retira la anterior (primero el registro, luego el objeto). **La derivada nueva lleva las zonas de la anterior más las nuevas** (migración 0014, `media_objects.blur_regions`): como se genera desde el original privado, sin esa suma una republicación destaparía lo ya borrado (lo detectó una revisión de seguridad automática el 2026-12-01; lo cubren un test unitario que falla con el código anterior y uno de integración). Quitar una zona ya borrada no está permitido; el máximo de 20 cuenta la suma. Una versión sin registro de zonas no se reemplaza (falla cerrada, ver historial). Sirve para atender la solicitud de un titular que pide que lo quiten de una foto sin perder la evidencia (PRIVACY_COMPLIANCE §5, procedimiento 2).
- La auditoría (`MEDIA_APPROVED`) guarda las zonas y si se reemplazó una versión pública; las zonas no son datos personales.

## Alternativas consideradas
- **Publicar la foto al instante:** expone datos personales sin control. Rechazada.
- **Desenfoque automático obligatorio desde el MVP:** añade un modelo y su evaluación antes de tener datos. Pospuesta.

## Consecuencias
+ Cumplimiento razonable de la minimización de datos (Ley 1581/2012, pendiente de revisión legal).
− Carga de moderación. Hay que medirla en el piloto.
