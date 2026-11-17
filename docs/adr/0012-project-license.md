# ADR-0012 — Licencia del proyecto EcoVision

**Estado:** Aceptado · **Fecha:** 2026-11-17

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Creado tras la decisión Q-5: preferencia por open source, para que otras comunidades usen y adapten EcoVision. |
| 2026-11-17 | **Aceptado** | DP-3: código Apache-2.0, documentación CC BY 4.0, datos y modelos con licencia por artefacto. Se descarta la alternativa AGPL-3.0. |

## Contexto
- Objetivo: que otras comunidades, organizaciones y, potencialmente, entidades públicas puedan usar, adaptar y desplegar EcoVision.
- El proyecto tiene tres tipos de artefactos con necesidades distintas: **código**, **documentación** y **datos o modelos** (territorios, fotos, pesos).
- Dependencias principales con licencias permisivas: FastAPI (MIT), SQLAlchemy (MIT), React (MIT), MapLibre GL JS (BSD-3), Pillow (MIT-CMU), OpenCV (Apache-2.0), PyTorch (BSD), RF-DETR (Apache-2.0). PostgreSQL y PostGIS se usan como servidores externos por red (PostGIS es GPL-2.0, pero EcoVision no lo enlaza ni lo distribuye modificado).

## Comparación

| Licencia | Tipo | Uso y adaptación por terceros | ¿Obliga a compartir mejoras? | Patentes | Compatibilidad | Encaje con EcoVision |
|---|---|---|---|---|---|---|
| **Apache-2.0** | Permisiva | Máxima: cualquiera puede usar, modificar y desplegar, incluso en productos cerrados | No | **Concesión explícita** de patentes y terminación en caso de litigio | Compatible con GPL-3.0/AGPL-3.0 (en un sentido). Incompatible con GPL-2.0-only. | ✅ Facilita la adopción por municipios, contratistas y ONG. Exige NOTICE y documentar los cambios. |
| **MIT** | Permisiva | Máxima | No | Sin cláusula explícita | Muy amplia | ✅ Más simple, pero sin protección de patentes. |
| **MPL-2.0** | Copyleft débil (por archivo) | Alta | Solo los archivos MPL modificados | Sí | Compatible con GPL | 🟡 Término medio, poco habitual en este tipo de proyectos. |
| **GPL-3.0** | Copyleft fuerte | Alta | Sí, **al distribuir**. No cubre el uso como servicio web. | Sí | — | 🟡 En una plataforma web casi no protege: el despliegue SaaS no es distribución. |
| **AGPL-3.0** | Copyleft fuerte de red | Alta, pero quien despliegue una versión modificada debe ofrecer su código a los usuarios | **Sí, también como servicio web** | Sí | Permitiría usar Ultralytics YOLO (AGPL) | 🟡 Garantiza que las mejoras vuelvan a la comunidad, pero puede disuadir a entidades públicas, contratistas y empresas aliadas. |
| **EUPL-1.2** | Copyleft (incluye uso en red) | Alta. Pensada para el sector público. | Sí | Sí | Lista de compatibilidad con GPL, AGPL y MPL, entre otras | 🟡 Interesante para el sector público, pero poco conocida en Colombia. |

**Documentación:** CC BY 4.0 (atribución, permite adaptación).
**Datos:** cada dataset con su propia licencia. Los límites territoriales mantienen la de su fuente oficial. Los datos derivados de OSM son ODbL. Las fotos ciudadanas siguen lo que se defina en los términos de uso (DP-7). **No se publican datos personales.**
**Pesos de modelos propios:** licencia explícita en la tarjeta del modelo, compatible con las licencias de los pesos base y de los datos de entrenamiento.

## Decisión
- **Código: Apache-2.0.** Maximiza la reutilización por otras comunidades e instituciones, incluye protección de patentes y es compatible con todas las dependencias previstas (incluido RF-DETR). Ultralytics queda excluido (ADR-0007).
- **Documentación: CC BY 4.0.**
- **Datos y modelos:** licencia por artefacto, registrada en `geo.data_sources` y en las tarjetas de modelo.
- Ficheros: `LICENSE` (Apache-2.0), `NOTICE`, `docs/LICENSE` (CC BY 4.0), cabecera SPDX (`SPDX-License-Identifier: Apache-2.0`) en el código fuente y política de contribución con DCO (Developer Certificate of Origin), sin CLA.

**Alternativa descartada: AGPL-3.0.** Habría obligado a que cualquier despliegue modificado compartiera su código, a costa de una menor adopción institucional.

## Consecuencias
+ Sin fricción legal para adoptar EcoVision o integrarlo en otros sistemas.
− Un tercero puede crear un derivado cerrado. Se mitiga con gobernanza comunitaria y la marca "EcoVision", que no queda cubierta por la licencia.
− Se requiere un control de licencias de dependencias en CI.
