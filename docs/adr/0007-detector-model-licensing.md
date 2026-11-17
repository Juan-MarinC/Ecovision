# ADR-0007 — Licencia del modelo de detección

**Estado:** Aceptado · **Fecha:** 2026-11-17

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Pendiente | Versión inicial: la decisión dependía de Q-5. |
| 2026-11-17 | **Propuesto (rev. 2)** | Q-5: preferencia por open source. **No se integra Ultralytics YOLO** hasta resolver su compatibilidad. Se verificaron las licencias del código (API de GitHub) y de los pesos (README oficiales). La recomendación cambia de "opción C provisional" a **RF-DETR Nano a Large** como candidato principal. Pendiente de aprobación (DP-4). |
| 2026-11-17 | Aceptado (sin cambios de decisión) | Revisión de los pesos de RT-DETR y YOLOX: ninguno declara una licencia separada para sus pesos. Esto refuerza la elección de RF-DETR, que sí la declara. |
| 2026-11-17 | **Aceptado** | DP-4: se evaluarán RF-DETR Nano a Large (principal) y D-FINE con pesos entrenados solo con COCO (comparación). Coherente con la licencia Apache-2.0 del proyecto (ADR-0012). Ultralytics excluido. |

## Contexto
El documento maestro propone YOLO. La licencia del proyecto será open source, pero aún no está decidida (ADR-0012). La licencia de un detector afecta a dos cosas por separado: **el código** (biblioteca de entrenamiento e inferencia) y **los pesos** (que pueden heredar los términos de los datos con que se entrenaron).

## Verificación (2026-11-17)

| Detector | Licencia del código | Licencia de los pesos | Fuente | Compatible con Apache-2.0 |
|---|---|---|---|---|
| **Ultralytics YOLO** (v8/11/26) | AGPL-3.0 | AGPL-3.0, extendida a los modelos entrenados con su código. Hay licencia Enterprise de pago. | API GitHub `ultralytics/ultralytics`; ultralytics.com/license | ❌ (✅ solo si EcoVision es AGPL-3.0) |
| **RF-DETR** (Roboflow) | Apache-2.0 | **Nano, Small, Medium y Large: Apache-2.0.** Atto, Femto, Pico, XL y 2XL: Roboflow PML 1.0 (el autoalojamiento comercial requiere Enterprise). `pip install rfdetr` solo instala la parte Apache. | API GitHub `roboflow/rf-detr`; README §License | ✅ (tamaños Nano a Large) |
| **D-FINE** | Apache-2.0 | Su README advierte que los checkpoints entrenados o preentrenados con **Objects365** (`*_obj365`, `*_obj2coco`) pueden estar sujetos a los términos de ese dataset y no deben considerarse liberados para uso comercial. | API GitHub `Peterande/D-FINE`; README | ✅ código. ⚠️ Usar solo checkpoints entrenados únicamente con COCO o entrenar desde cero. |
| **RT-DETR** (lyuwenyu) | Apache-2.0 | Sin licencia separada para los pesos (revisado el 2026-11-17). Muchos checkpoints están convertidos desde Paddle. Hay variantes solo COCO y variantes "COCO + Objects365". | API GitHub `lyuwenyu/RT-DETR`; READMEs v1 y v2 | ✅ código. ⚠️ Pesos sin declaración explícita. |
| **YOLOX** (Megvii) | Apache-2.0 | Pesos COCO en GitHub Releases, sin licencia separada (revisado el 2026-11-17) | API GitHub; README | ✅ código. ⚠️ Pesos sin declaración explícita. Poca actividad. |
| **torchvision** | BSD-3-Clause | La documentación de torchvision indica que los pesos pueden tener términos propios | API GitHub `pytorch/vision` | ✅ código. Pesos por confirmar por modelo. |
| **OpenCV** (preprocesado) | Apache-2.0 | — | API GitHub | ✅ |

**Riesgo residual común:** casi todos los pesos preentrenados usan COCO, cuyas imágenes provienen de Flickr con licencias diversas. Es una práctica muy extendida, pero no está exenta de discusión. Se documentará en la tarjeta del modelo. El ajuste fino con datos propios consentidos (F5b) reduce la dependencia de esos pesos.

## Decisión
1. **Ultralytics YOLO queda excluido.** El proyecto es Apache-2.0 (ADR-0012) y no hay licencia comercial.
2. **Candidato principal para F5a: RF-DETR (Nano a Large)**, con código y pesos Apache-2.0 declarados por el autor y paquete base sin componentes PML.
3. **Candidato de comparación: D-FINE**, solo con checkpoints entrenados únicamente con COCO.
4. El puerto `Detector` del `ai-engine` se mantiene independiente del modelo. La elección final se hace con métricas sobre el conjunto de prueba local (F5a).
5. Antes de cada integración se registran en la tarjeta del modelo: el commit o versión del código, la URL y el hash de los pesos, la licencia de cada uno y los datasets de entrenamiento.
6. **CI:** una comprobación de licencias de dependencias (p. ej., `pip-licenses` o equivalente) falla si aparece una dependencia AGPL/GPL no aprobada en `ai-engine`.

## Consecuencias
+ No hay conflicto de licencia con Apache-2.0 ni con AGPL-3.0.
+ El riesgo queda acotado al adaptador del detector.
− RF-DETR depende en gran medida de un único proveedor (Roboflow). Mitigación: el puerto `Detector` y D-FINE como alternativa.
− Hay que vigilar los cambios de licencia en futuras versiones (fijar versiones exactas).
