"""Lectura de la foto por URL prefirmada (ADR-0003), solo desde el almacenamiento propio."""

import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlsplit

MAX_BYTES = 12 * 1024 * 1024
TIMEOUT_S = 10


class ImageNotAllowed(Exception):
    """La URL no apunta al almacenamiento configurado (evita usar el motor contra otros hosts)."""


class ImageTooLarge(Exception):
    pass


class FetchFailed(Exception):
    """Almacenamiento caído o URL vencida: el backend reintenta con una URL nueva."""


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None  # una redirección podría sacar la petición del almacenamiento


_OPENER = urllib.request.build_opener(_NoRedirects)


def _origin(url: str) -> tuple[str, str]:
    parts = urlsplit(url)
    return parts.scheme.lower(), parts.netloc.lower()


def fetch(url: str, allowed_origin: str) -> bytes:
    scheme, _ = _origin(url)
    if scheme not in ("http", "https") or _origin(url) != _origin(allowed_origin):
        raise ImageNotAllowed("La imagen debe venir del almacenamiento de EcoVision")
    try:
        with _OPENER.open(url, timeout=TIMEOUT_S) as response:  # noqa: S310 - origen comprobado
            content: bytes = response.read(MAX_BYTES + 1)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise FetchFailed(str(exc)) from exc
    if len(content) > MAX_BYTES:
        raise ImageTooLarge("La imagen supera el tamaño permitido")
    return content
