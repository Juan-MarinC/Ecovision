"""Cifrado del secreto TOTP en reposo con AES-256-GCM (DATABASE_DESIGN `mfa_secret_enc`)."""

import hashlib
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_VERSION = b"\x01"  # permite rotar el formato o la clave sin ambigüedad


class AesGcmCipher:
    def __init__(self, key_material: str) -> None:
        if len(key_material) < 16:
            raise ValueError("MFA_ENCRYPTION_KEY debe tener al menos 16 caracteres aleatorios")
        # La clave de 256 bits se deriva del valor configurado: admite cualquier cadena aleatoria.
        self._aead = AESGCM(hashlib.sha256(key_material.encode()).digest())

    def encrypt(self, plain: bytes, context: bytes) -> bytes:
        """`context` (el id del usuario) va autenticado: el secreto no sirve en otra cuenta."""
        nonce = os.urandom(12)
        return _VERSION + nonce + self._aead.encrypt(nonce, plain, context)

    def decrypt(self, blob: bytes, context: bytes) -> bytes:
        if blob[:1] != _VERSION:
            raise ValueError("Formato de secreto cifrado desconocido")
        try:
            return self._aead.decrypt(blob[1:13], blob[13:], context)
        except InvalidTag as exc:
            raise ValueError("El secreto cifrado no es válido para esta cuenta") from exc
