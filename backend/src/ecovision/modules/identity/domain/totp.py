"""Segundo factor TOTP (RFC 6238, compatible con las apps de autenticación habituales). Python puro.

ADR-0008: obligatorio para ADMIN. Cada código sirve una sola vez (se recuerda el último paso)."""

import base64
import hashlib
import hmac
import secrets
import struct
from collections.abc import Iterable
from urllib.parse import quote

from ecovision.modules.identity.domain.model import (
    InvalidCredentials,
    Role,
    RoleAssignment,
)
from ecovision.shared.kernel import DomainError

STEP_S = 30
DIGITS = 6
DRIFT_STEPS = 1  # [H] se acepta el paso anterior y el siguiente (relojes desfasados ±30 s)
ISSUER = "EcoVision Medellín"


class MfaRequired(DomainError):
    code = "MFA_REQUIRED"


class InvalidMfaCode(InvalidCredentials):
    """Cuenta como intento fallido de login: el bloqueo frena la fuerza bruta de 6 dígitos."""

    code = "MFA_INVALID"


class MfaEnrollmentRequired(DomainError):
    code = "MFA_ENROLLMENT_REQUIRED"


class MfaEnrollmentError(DomainError):
    code = "MFA_ENROLLMENT_ERROR"


def mfa_required(assignments: Iterable[RoleAssignment]) -> bool:
    return any(a.role is Role.ADMIN for a in assignments)


def new_secret() -> bytes:
    return secrets.token_bytes(20)  # 160 bits, lo que recomienda RFC 4226


def code_at(secret: bytes, step: int, digits: int = DIGITS) -> str:
    """HOTP (RFC 4226) con HMAC-SHA1 sobre el número de paso."""
    mac = hmac.new(secret, struct.pack(">Q", step), hashlib.sha1).digest()
    offset = mac[-1] & 0x0F
    value = struct.unpack(">I", mac[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(value % 10**digits).zfill(digits)


def matching_step(secret: bytes, code: str, unix_time: float, last_step: int | None) -> int | None:
    """Paso cuyo código coincide, solo si es posterior al último usado (sin repeticiones)."""
    clean = code.replace(" ", "")
    if len(clean) != DIGITS or not clean.isdigit():
        return None
    current = int(unix_time) // STEP_S
    for step in range(current - DRIFT_STEPS, current + DRIFT_STEPS + 1):
        if (last_step is None or step > last_step) and hmac.compare_digest(
            code_at(secret, step), clean
        ):
            return step
    return None


def manual_key(secret: bytes) -> str:
    """Clave para escribir a mano en la app (Base32 sin relleno, en grupos de 4)."""
    b32 = base64.b32encode(secret).decode().rstrip("=")
    return " ".join(b32[i : i + 4] for i in range(0, len(b32), 4))


def provisioning_uri(secret: bytes, email: str) -> str:
    b32 = base64.b32encode(secret).decode().rstrip("=")
    label = quote(f"{ISSUER}:{email}")
    return (
        f"otpauth://totp/{label}?secret={b32}&issuer={quote(ISSUER)}"
        f"&algorithm=SHA1&digits={DIGITS}&period={STEP_S}"
    )
