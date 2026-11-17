from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError


class Argon2Hasher:
    """Argon2id con los parámetros por defecto de argon2-cffi (perfil RFC 9106)."""

    def __init__(self) -> None:
        self._ph = PasswordHasher()
        self._dummy_hash = self._ph.hash("dummy-password-for-timing-only")

    def hash(self, password: str) -> str:
        return self._ph.hash(password)

    def verify(self, password_hash: str | None, password: str) -> bool:
        try:
            return self._ph.verify(password_hash or self._dummy_hash, password) and bool(
                password_hash
            )
        except VerificationError, InvalidHashError:
            return False

    def needs_rehash(self, password_hash: str) -> bool:
        return self._ph.check_needs_rehash(password_hash)
