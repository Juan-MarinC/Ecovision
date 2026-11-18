# ADR-0014 — Mapa base autoalojado con Protomaps/PMTiles

**Estado:** Aceptado · **Fecha:** 2026-11-17

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Resultado de la tarea T-1.6 (evaluación en EXTERNAL_SOURCES §5). |
| 2026-11-17 | **Aceptado** | DP-9 aprobada por el responsable del proyecto. El tamaño del extracto sigue pendiente de medir (T-2.14). |
| 2026-11-17 | Aceptado (medición) | Medición en seco con `pmtiles extract --dry-run`: para el municipio de Medellín, 683 teselas y **10 MB**. Confirma que el coste de almacenamiento y transferencia es despreciable. |
| 2026-11-17 | Aceptado (spike T-2.14 validado) | Recorte real descargado (10,0 MB, MVT de zoom 0 a 15) y servido desde SeaweedFS (`tiles/basemap/basemap.pmtiles`). Lectura anónima limitada al bucket `tiles` mediante la identidad `anonymous` con `Read:tiles`. Range verificado (206), escritura anónima rechazada (403) y tesela real de Tejelo leída por HTTP. Pendiente para F4: fuentes, sprites y CORS. |

## Contexto
MapLibre GL JS necesita una fuente de teselas. Requisitos: coste cero o muy bajo, sin claves ni límites que rompan el piloto, licencia clara, que las otras comunidades puedan replicarlo (ADR-0012) y que no envíe datos de navegación de los ciudadanos a terceros (PRIVACY_COMPLIANCE).

## Decisión
- **Producción y piloto:** extracto **Protomaps** del Valle de Aburrá en formato **PMTiles**, generado con `pmtiles extract` a partir de la descarga gratuita del planeta y servido como **archivo estático** (peticiones HTTP *range*) desde el almacenamiento de objetos o el proxy del propio despliegue. En el frontend se usan el protocolo `pmtiles` de MapLibre y los estilos y recursos (fuentes y sprites) de Protomaps, también autoalojados.
- **Atribución obligatoria** visible en el mapa: "© OpenStreetMap contributors" (ODbL), más la de Protomaps según su documentación.
- **Actualización:** regenerar el extracto periódicamente **[H: trimestral]** con una tarea documentada. Al expandirse a nuevos territorios basta con ampliar el área del extracto.
- **Desarrollo y respaldo:** la instancia pública de OpenFreeMap, sin claves. **No** se usa en producción porque se ofrece "as-is" y puede cambiar.
- **Descartados para producción:** teselas ráster y vectoriales de la OSMF (sin SLA y con capacidad limitada, según su propia política) y proveedores comerciales con clave.

## Alternativas consideradas
Ver EXTERNAL_SOURCES §5.

## Consecuencias
+ Coste cero, sin claves, sin límites de terceros y sin un encargado más que reciba la IP y la zona consultada por los ciudadanos.
+ Funciona igual en cualquier hosting y otras comunidades lo replican con su propio extracto.
− Hay que generar y actualizar el extracto y autoalojar fuentes y sprites.
− El tamaño del extracto del Valle de Aburrá **no está medido**. Se mide en el spike T-2.14 junto con el soporte de peticiones *range* del proveedor S3 elegido (ADR-0006).
