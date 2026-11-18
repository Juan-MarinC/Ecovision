"""Reporte ciudadano (DOMAIN_MODEL §2.1, §3.1, §3.4). Python puro."""

import re
import secrets
import unicodedata
from dataclasses import dataclass
from enum import StrEnum

from ecovision.shared.kernel import DomainError, NotFoundError

MAX_PHOTOS = 3  # [H] fotos por reporte (la primera + adicionales del ciudadano)
MAX_DESCRIPTION = 500  # RN-02
SPECIAL_CATEGORY = "SPECIAL_HAZARDOUS"

# Crockford Base32: sin I, L, O ni U, fácil de dictar por teléfono.
_CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
_CODE_RE = re.compile(r"^EV-[0-9A-HJKMNP-TV-Z]{8}$")
_DICTATION_FIXES = str.maketrans({"O": "0", "I": "1", "L": "1"})


class OutOfCoverage(DomainError):
    code = "OUT_OF_COVERAGE"


class CategoryInactive(DomainError):
    code = "CATEGORY_INACTIVE"


class InvalidReport(DomainError):
    code = "INVALID_REPORT"


class ReportNotFound(NotFoundError):
    code = "NOT_FOUND"


class InvalidReporterToken(DomainError):
    code = "INVALID_REPORTER_TOKEN"


class ReportClosed(DomainError):
    code = "REPORT_CLOSED"


class IdempotencyConflict(DomainError):
    code = "IDEMPOTENCY_CONFLICT"


class ReportStatus(StrEnum):
    RECEIVED = "RECEIVED"
    UNDER_REVIEW = "UNDER_REVIEW"
    NEEDS_INFO = "NEEDS_INFO"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    DUPLICATE = "DUPLICATE"


TERMINAL = frozenset({ReportStatus.ACCEPTED, ReportStatus.REJECTED, ReportStatus.DUPLICATE})


class LocationSource(StrEnum):
    GPS = "GPS"
    MANUAL = "MANUAL"
    GPS_ADJUSTED = "GPS_ADJUSTED"


class SpecialSubtype(StrEnum):
    ELECTRONIC = "ELECTRONIC"
    BATTERIES = "BATTERIES"
    TIRES = "TIRES"
    CHEMICALS_OILS = "CHEMICALS_OILS"
    MEDICAL_BIOHAZARD = "MEDICAL_BIOHAZARD"
    ASBESTOS = "ASBESTOS"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True, slots=True)
class PublicStatus:
    code: str
    label: str
    color: str


# Proyección pública (§3.4, RN-31): un reporte pendiente NUNCA se presenta como punto confirmado.
_PENDING = PublicStatus("PENDING_VERIFICATION", "Pendiente de verificación", "yellow")
_PUBLIC = {
    ReportStatus.RECEIVED: _PENDING,
    ReportStatus.UNDER_REVIEW: _PENDING,
    ReportStatus.NEEDS_INFO: _PENDING,
    ReportStatus.REJECTED: PublicStatus("NOT_PUBLISHED", "No publicado", "none"),
    ReportStatus.DUPLICATE: PublicStatus("MERGED", "Unido a otro reporte", "none"),
}
HISTORY_LABELS = {
    ReportStatus.RECEIVED: "Recibido",
    ReportStatus.UNDER_REVIEW: "En revisión",
    ReportStatus.NEEDS_INFO: "Necesitamos más información",
    ReportStatus.ACCEPTED: "Problema confirmado",
    ReportStatus.REJECTED: "No publicado",
    ReportStatus.DUPLICATE: "Unido a otro reporte",
}


def public_status(status: ReportStatus) -> PublicStatus:
    # ACCEPTED muestra el estado de su punto crítico (F4); hasta entonces, "confirmado".
    return _PUBLIC.get(status, PublicStatus("CONFIRMED", "Problema confirmado", "red"))


def new_public_code() -> str:
    return "EV-" + "".join(secrets.choice(_CROCKFORD) for _ in range(8))


def normalize_public_code(raw: str) -> str:
    """Acepta minúsculas, espacios y confusiones típicas al dictar (O/0, I/L/1)."""
    compact = re.sub(r"[\s-]", "", raw.upper())
    body = compact.removeprefix("EV").translate(_DICTATION_FIXES)
    code = f"EV-{body}"
    if not _CODE_RE.match(code):
        raise ReportNotFound("No encontramos un reporte con ese código")
    return code


def normalize_description(raw: str | None) -> str | None:
    """RN-02: texto plano, sin caracteres de control (salvo saltos de línea), máximo 500."""
    if raw is None:
        return None
    text = "".join(
        ch for ch in raw if ch == "\n" or not unicodedata.category(ch).startswith("C")
    ).strip()
    if len(text) > MAX_DESCRIPTION:
        raise InvalidReport(f"La descripción admite como máximo {MAX_DESCRIPTION} caracteres")
    return text or None


def resolve_subtype(category: str, subtype: SpecialSubtype | None) -> SpecialSubtype | None:
    """DP-2: subtipo opcional solo en residuos especiales (por defecto, "No estoy seguro")."""
    if category == SPECIAL_CATEGORY:
        return subtype or SpecialSubtype.UNKNOWN
    if subtype is not None:
        raise InvalidReport("El subtipo solo aplica a residuos peligrosos o especiales")
    return None
