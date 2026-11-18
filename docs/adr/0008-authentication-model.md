# ADR-0008 — Autenticación: sesiones opacas para el personal y código + token para reportes anónimos

**Estado:** Aceptado · **Fecha:** 2026-11-17

## Contexto
Los ciudadanos deben poder reportar sin registrarse. El personal (moderadores, admins, organizaciones) necesita autenticación robusta, revocable y con alcance territorial.

## Decisión
- **Personal:** email + contraseña (Argon2id). Sesión opaca: token aleatorio en una cookie `HttpOnly; Secure; SameSite=Strict`, con su hash guardado en `identity.sessions`. Token CSRF en las operaciones mutables. TOTP obligatorio para ADMIN. Bloqueo progresivo.
- **Ciudadano anónimo:** `public_code` (consulta) + `reporter_token` de 256 bits devuelto una sola vez y guardado en el dispositivo. En la base de datos solo se almacena su hash.
- **Autorización:** RBAC con alcance territorial jerárquico, comprobado en los casos de uso.

## Alternativas consideradas
- **JWT en `localStorage`:** vulnerable a XSS y difícil de revocar. Rechazada.
- **Keycloak u otro IdP externo:** potente, pero otro servicio que operar para pocas decenas de usuarios del personal. Rechazada por ahora. Si en el futuro se necesita SSO con entidades, se añade un adaptador OIDC.
- **Cuentas ciudadanas obligatorias:** contradicen el requisito. Las cuentas opcionales quedan pendientes de Q-7.

## Consecuencias
+ Revocación inmediata y superficie de ataque reducida.
− Requiere que el frontend del panel y la API compartan sitio (mismo dominio o subdominios) para las cookies `SameSite=Strict`.

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Versión inicial |
| 2026-11-17 | **Aceptado** | Aceptación formal por el responsable del proyecto (puerta G1), sin objeciones. |
| 2026-11-17 | Aceptado (implementado, T-2.10) | Sesiones opacas con hash SHA-256 del token, Argon2id (argon2-cffi, perfil RFC 9106), CSRF por cabecera `X-CSRF-Token` y RBAC territorial. El login responde 200 (no 204) para poder devolver el token CSRF. Si el login falla, la transacción se confirma igualmente para que el contador de bloqueo y la auditoría persistan (cubierto por un test de integración). TOTP queda para F4. |
| 2026-11-17 | Aceptado (corrección de seguridad) | Una revisión automática detectó una condición de carrera: con intentos simultáneos se perdían incrementos del contador de fallos y se podía saltar el bloqueo (reproducido: 10 intentos en paralelo dejaban el contador en 1). Corrección: el login bloquea la fila del usuario (`SELECT … FOR UPDATE`), lo que serializa los intentos por cuenta. Lo cubre un test de concurrencia (10 intentos → contador 5, solo 5 contraseñas comprobadas). El límite por IP en el borde sigue pendiente (T-2.12). |
| 2026-11-17 | Aceptado (detalle del token anónimo, T-3.2) | El `reporter_token` se deriva como `HMAC-SHA256(secreto, "reporter:" + Idempotency-Key)`. Si el ciudadano reenvía porque perdió la respuesta, recupera el mismo token sin que el servidor lo guarde en claro (solo se almacena su hash). Con la misma clave y otros datos, la API responde 409. |
