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
