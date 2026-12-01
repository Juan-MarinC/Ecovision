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
| 2026-11-18 | Aceptado (TOTP implementado, F4) | TOTP RFC 6238 (SHA-1, 6 dígitos, 30 s, ±1 paso) con la biblioteca estándar, probado con los vectores del RFC. Secreto cifrado en reposo con AES-256-GCM (`cryptography`, aprobada por el responsable) y el id del usuario como dato autenticado; clave en `MFA_ENCRYPTION_KEY`. Login en dos envíos: tras una contraseña correcta se pide el código (`MFA_REQUIRED`, no cuenta como fallo); un código erróneo o repetido cuenta para el bloqueo (`MFA_INVALID`). Cada código sirve una vez (`mfa_last_step`). Un ADMIN sin TOTP solo puede configurarlo (`MFA_ENROLLMENT_REQUIRED` en el resto del panel). Alta con clave manual y enlace `otpauth://` (sin QR para no añadir otra dependencia). Recuperación: `cli reset-mfa`, auditada. |
| 2026-12-01 | Aceptado (gestión del personal) | Alta, roles, desactivación y restablecimiento desde el panel, solo para ADMIN. El servidor genera contraseñas temporales (16 caracteres sin ambigüedades, ~79 bits) que se muestran una sola vez y nunca van a la auditoría; con una temporal la sesión solo sirve para cambiarla (migración 0013, `password_change_required`, 403 `PASSWORD_CHANGE_REQUIRED`). Cambio de la propia contraseña con lista de comunes escrita para el proyecto (sin servicios externos de contraseñas filtradas: enviarían datos fuera); una contraseña actual errónea cuenta para el bloqueo. Salvaguardas: nadie se desactiva ni se quita su rol ADMIN, y siempre queda un ADMIN activo (filas bloqueadas con `FOR UPDATE`). Restablecer el TOTP sigue siendo solo por CLI. |
| 2026-11-18 | Aceptado (corrección de seguridad) | Una revisión automática detectó que el segundo factor se calculaba sobre el usuario y no sobre la sesión: una sesión abierta con la contraseña antes del alta pasaba a tener acceso completo en cuanto la persona activaba el TOTP en otra. Corrección (migración 0012): `identity.sessions.mfa_verified`, que solo se marca si la sesión se creó con un código válido o si en ella se completó el alta; al activar el TOTP se cierran las demás sesiones, y al restablecerlo (`reset-mfa`) se cierran todas. Lo cubre un test que reproduce el ataque y falla con el código anterior. |
