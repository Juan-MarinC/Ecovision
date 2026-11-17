# ADR-0013 — Prueba de despliegue económica con límites de consumo

**Estado:** Propuesto (etapa 0 autorizada; etapas 1-2 pendientes de DP-6) · **Fecha:** 2026-11-17

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Creado por la decisión Q-6. **No se contrata ni se crea ninguna cuenta.** Los precios citados provienen de fuentes de noviembre de 2026, son volátiles y deben verificarse en la web oficial el día de la decisión. |
| 2026-11-17 | Propuesto (etapa 0 autorizada) | El responsable aplaza DP-6 (presupuesto) hasta tener el proyecto funcionando en local. La **etapa 0** (local, coste cero, datos sintéticos) no requiere presupuesto. Las etapas 1 y 2 quedan detrás de la puerta G3b. Los precios se revisarán entonces. |

## Contexto
- Iniciativa independiente sin presupuesto aprobado. El responsable del tratamiento de datos está pendiente (DP-5).
- Carga del piloto baja (cientos o miles de reportes). Todo el stack corre con Docker Compose: PostGIS, API, worker, proxy, almacenamiento y, desde F5, `ai-engine` en CPU.
- Requisitos de memoria estimados **[H]**: 2-4 GB sin IA y 6-8 GB con `ai-engine` en CPU.
- El mercado de VPS baratos subió de precio en 2026: Hetzner aplicó subidas en abril y junio, con problemas de disponibilidad en sus planes económicos, y OVH subió en marzo. El nivel Always Free de Oracle Cloud redujo su asignación ARM (fuentes secundarias con fechas contradictorias).
- La mayoría de nubes grandes **no tienen un tope de gasto duro**, solo alertas. La forma más fiable de limitar el gasto es un **precio fijo mensual** o un plan que **no permita cargos**.

## Etapas propuestas

| Etapa | Qué | Datos | Coste | Tope de gasto | Condición para avanzar |
|---|---|---|---|---|---|
| **0. Local** | Docker Compose en el equipo de desarrollo y CI en GitHub Actions | Solo sintéticos | 0 | N/A | Arquitectura aprobada y desbloqueo de la implementación |
| **1. Prueba remota gratuita** (2-6 semanas) | Despliegue de staging para probar TLS, PWA en móviles reales, rendimiento y copias de seguridad | **Solo sintéticos. Ningún dato personal real.** | 0 | Plan sin cargos (ver opciones) | F3 terminado |
| **2. Piloto** | Despliegue del piloto en Tejelo | Reales | Presupuesto mensual fijo a aprobar | Precio fijo del VPS, sin servicios por consumo | DP-5 resuelto, `PRIVACY_COMPLIANCE.md` §6 completo y presupuesto aprobado |

## Opciones evaluadas

| Opción | Coste | Tope de gasto | Ventajas | Riesgos | Etapa |
|---|---|---|---|---|---|
| **A. AWS Free Plan** (cuentas nuevas desde 15-jul-2025) | 0. Hasta US$200 en créditos, 6 meses. | Fuentes oficiales y de AWS re:Post indican que las cuentas del plan gratuito **no generan cargos** hasta pasar a plan de pago | Infraestructura estándar y fiable | Restricciones de servicios. La cuenta se cierra al expirar si no se pasa a plan de pago. **Solo sirve para una prueba temporal.** | 1 |
| **B. Oracle Cloud Always Free** | 0 | No se cobra si se mantiene dentro de los límites gratuitos | ARM con varios GB de RAM gratis | Asignación reducida en 2026; reclamación de instancias inactivas (criterios por verificar en la web oficial); errores frecuentes de "sin capacidad" para ARM; cuentas en prueba con instancias deshabilitadas si se excede el límite. **Poco fiable para un piloto.** | 1 (alternativa) |
| **C. VPS de precio fijo** (proveedores europeos o estadounidenses de bajo coste) | Rango orientativo según los rastreadores de 2026: ~US$6-15/mes por 4-8 GB de RAM. **Verificar.** | **Natural**: precio fijo mensual, tráfico incluido según el plan | Simple, portable y predecible. Un solo encargado del tratamiento (menos transmisiones internacionales). | Precios volátiles, disponibilidad irregular de los planes baratos, sin región en Colombia (latencia aceptable desde EE. UU. o Europa para esta aplicación) | **2 (recomendada)** |
| **D. Combinación de niveles gratuitos gestionados** (estáticos en CDN, Postgres gestionado con PostGIS, object storage con nivel gratuito) | 0 en volumen bajo | Variable según el proveedor | Sin servidor que mantener | **Varios encargados que reciben datos personales** (más contratos y transmisiones), límites de cada nivel gratuito, más acoplamiento a proveedores y difícil de replicar por otras comunidades | No recomendada |
| **E. Cloudflare R2** (solo almacenamiento de objetos) | 10 GB-mes de almacenamiento y operaciones gratuitas al mes, salida gratis (documentación oficial) | Por verificar si exige medio de pago y cómo se comporta al exceder el límite | API S3 compatible con ADR-0006 y sin coste de salida | Un encargado más | Complemento opcional de C |

## Decisión propuesta
1. **Etapa 0 inmediatamente después de desbloquear la implementación**, con coste cero.
2. **Etapa 1 con la opción A** (AWS Free Plan) y datos **exclusivamente sintéticos**. Alternativa: B. Duración máxima acotada. Se configura una alerta de presupuesto aunque el plan no genere cargos.
3. **Etapa 2 con la opción C**: un único VPS de precio fijo con Docker Compose, almacenamiento de objetos en el mismo host o en R2, y copias de seguridad cifradas fuera del host. El proveedor se elige comparando precio vigente, país del centro de datos (Circular SIC sobre países adecuados), términos de tratamiento de datos (DPA) y disponibilidad.
4. **Portabilidad:** sin servicios propietarios en el núcleo. Todo se describe en `infra/compose`, para que otra comunidad pueda desplegarlo en su propio proveedor.

## Límites de consumo en la aplicación (independientes del proveedor)
- Tamaño máximo de foto y compresión en el cliente (reduce almacenamiento y tráfico).
- Límites de frecuencia en el proxy y en la API (API_DESIGN §5).
- Cuota de almacenamiento monitorizada, con alerta al 70 % y 90 % **[H]**.
- `ai-engine` con concurrencia 1 en CPU y cola en el outbox, en vez de escalar.
- Purgas automáticas (DATABASE_DESIGN §8).

## Consecuencias
+ Coste cero hasta tener responsable legal y presupuesto aprobado.
+ Gasto acotado por diseño en el piloto.
− La etapa 1 en AWS no es reutilizable a largo plazo (la cuenta gratuita expira).
− El VPS exige operar parches, copias de seguridad y monitorización mínima (documentarlo en un runbook).
