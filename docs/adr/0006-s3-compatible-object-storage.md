# ADR-0006 — Almacenamiento de objetos S3-compatible detrás de un puerto (MinIO no recomendado)

**Estado:** Aceptado (el proveedor concreto se decide en el spike T-2.2) · **Fecha:** 2026-11-17

## Contexto
El stack proponía "MinIO o almacenamiento compatible". Según la investigación (EXTERNAL_SOURCES §7), desde octubre de 2025 MinIO Community se distribuye solo como código fuente, sin binarios ni imágenes Docker oficiales; la consola de administración se eliminó en mayo de 2025, y fuentes de 2026 indican modo de mantenimiento o repositorio archivado.

## Decisión
- El dominio y la aplicación dependen solo del puerto `ObjectStorage`. El único adaptador habla la API S3.
- Buckets: `media-private` (originales saneados), `media-public` (derivadas aprobadas), `tiles`, `environmental`.
- El proveedor de desarrollo y del piloto se elige en el spike T-2.2 según: licencia, imagen oficial mantenida, actividad del proyecto y facilidad de operación. Para producción también se considera S3 gestionado, según el hosting (Q-6).

## Alternativas consideradas
- **MinIO compilado desde el código fuente:** posible, pero hay que asumir la compilación, los parches de seguridad y un proyecto en mantenimiento. No recomendado.
- **Sistema de archivos local:** no escala a varias instancias y no ofrece URLs prefirmadas. Rechazado.

## Consecuencias
+ Cambiar de proveedor es cuestión de configuración.
− Hay una decisión pendiente que bloquea T-2.3 y T-2.7.

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Versión inicial |
| 2026-11-17 | Propuesto (sin cambios) | ADR-0013 añade como candidato gestionado el nivel gratuito de Cloudflare R2: 10 GB-mes, sin coste de salida, según su documentación. También existe la opción de almacenar en el mismo VPS con copia externa. La decisión sigue en el spike T-2.2. |
| 2026-11-17 | **Aceptado** | Aceptación formal (puerta G1). La decisión es el puerto S3 y la exclusión de MinIO; el proveedor concreto sigue en el spike T-2.2. |
| 2026-11-17 | Aceptado (spike T-2.2 resuelto) | Proveedor para desarrollo y piloto: **SeaweedFS 4.54**, con imagen oficial `chrislusf/seaweedfs`. Comparado con RustFS (Apache-2.0, 1.0.6), Garage (AGPL-3.0) y VersityGW (Apache-2.0): Apache-2.0, más de 10 años de madurez, imagen actualizada a diario y release del 2026-11-16. Credenciales S3 generadas desde variables de entorno (`infra/seaweedfs/entrypoint.sh`). Verificado: el gateway rechaza el acceso anónimo (HTTP 403). Falta probar las peticiones *range* (T-2.14). |
