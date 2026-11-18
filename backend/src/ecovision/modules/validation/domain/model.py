"""Validación ciudadana (DOMAIN_MODEL §2.3, RN-13, RN-15..17). Python puro.

Una validación es un aporte: nunca cambia el estado de un reporte ni de un lugar (RN-13)."""

from datetime import timedelta
from enum import StrEnum

from ecovision.shared.kernel import DomainError, NotFoundError

REPEAT_WINDOW = timedelta(hours=24)  # [H] RN-15


class ValidationKind(StrEnum):
    STILL_PRESENT = "STILL_PRESENT"
    APPEARS_CLEAN = "APPEARS_CLEAN"
    PHOTO_ONLY = "PHOTO_ONLY"


class TargetType(StrEnum):
    REPORT = "REPORT"
    CRITICAL_POINT = "CRITICAL_POINT"


class TargetNotFound(NotFoundError):
    code = "NOT_FOUND"


class TargetNotValidatable(DomainError):
    code = "TARGET_NOT_VALIDATABLE"


class AlreadyValidatedRecently(DomainError):
    code = "ALREADY_VALIDATED_RECENTLY"


class InvalidValidation(DomainError):
    code = "INVALID_VALIDATION"


def check_submission(kind: ValidationKind, has_photo: bool, device_hash: bytes | None) -> bytes:
    """Devuelve el hash del dispositivo, obligatorio para aplicar RN-15."""
    if device_hash is None:
        raise InvalidValidation("Falta el identificador del dispositivo")
    if kind is ValidationKind.PHOTO_ONLY and not has_photo:
        raise InvalidValidation("Agrega la foto")
    return device_hash
