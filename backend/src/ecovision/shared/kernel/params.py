"""Parámetros HTTP comunes a los paneles, sin frameworks: versión (If-Match) y cursor keyset."""

from datetime import datetime
from uuid import UUID

from ecovision.shared.kernel.errors import DomainError


class PreconditionRequired(DomainError):
    code = "PRECONDITION_REQUIRED"


class InvalidCursor(DomainError):
    code = "INVALID_CURSOR"


def expected_version(if_match: str | None) -> int:
    """If-Match obligatorio en mutaciones (concurrencia optimista); acepta "3", W/"3" o 3."""
    if not if_match:
        raise PreconditionRequired("Falta la cabecera If-Match con la versión del elemento")
    raw = if_match.removeprefix("W/").strip('"')
    if not raw.isdigit():
        raise PreconditionRequired("If-Match no es una versión válida")
    return int(raw)


def parse_cursor(raw: str | None) -> tuple[datetime, UUID] | None:
    if raw is None:
        return None
    try:
        at, _, rid = raw.partition("_")
        return datetime.fromisoformat(at), UUID(rid)
    except ValueError:
        raise InvalidCursor("El cursor de paginación no es válido") from None


def make_cursor(at: datetime, item_id: UUID) -> str:
    return f"{at.isoformat()}_{item_id}"
