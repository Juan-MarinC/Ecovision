import hashlib
import hmac


def pseudonymize(value: str | None, salt: bytes) -> bytes | None:
    """HMAC-SHA256 con sal secreta: permite contar por IP/dispositivo sin guardarlos en claro."""
    return hmac.new(salt, value.encode(), hashlib.sha256).digest() if value else None
