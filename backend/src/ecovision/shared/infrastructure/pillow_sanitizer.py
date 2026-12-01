import hashlib
import io
import warnings
from collections.abc import Sequence

from PIL import Image, ImageFilter, ImageOps

from ecovision.shared.media import (
    BlurRegion,
    ImageTooLarge,
    InvalidImage,
    SanitizedImage,
    UnsupportedImageType,
)

# Firmas de archivo aceptadas: no se confía en la extensión ni en el Content-Type del cliente.
_MAGIC = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")


def _is_allowed_signature(raw: bytes) -> bool:
    return raw.startswith(_MAGIC) or (raw[:4] == b"RIFF" and raw[8:12] == b"WEBP")


def _dhash(image: Image.Image) -> int:
    """Hash perceptual de diferencias (64 bits) para detectar fotos repetidas o casi iguales."""
    small = image.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    px = small.tobytes()  # modo L: un byte (0-255) por píxel
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | (px[row * 9 + col] > px[row * 9 + col + 1])
    return bits - (1 << 64) if bits >= 1 << 63 else bits  # con signo, para bigint


def _redact(image: Image.Image, regions: Sequence[BlurRegion], cells: int = 6) -> None:
    """Borra cada zona de forma irreversible: la reduce a `cells` píxeles promedio en su lado mayor
    (la información de un rostro o una placa no sobrevive) y la suaviza para que no se vea como un
    mosaico. Un desenfoque gaussiano suave, en cambio, a veces se puede revertir."""
    width, height = image.size
    for r in regions:
        left, top = int(r.x * width), int(r.y * height)
        right = max(left + 1, min(width, round((r.x + r.w) * width)))
        bottom = max(top + 1, min(height, round((r.y + r.h) * height)))
        box = (left, top, right, bottom)
        zone = image.crop(box)
        scale = cells / max(zone.size)
        tiny = zone.resize(
            (max(1, round(zone.width * scale)), max(1, round(zone.height * scale))),
            Image.Resampling.BOX,
        )
        smooth = tiny.resize(zone.size, Image.Resampling.BILINEAR)
        radius = max(2, min(zone.size) // 12)
        image.paste(smooth.filter(ImageFilter.GaussianBlur(radius)), box)


class PillowSanitizer:
    """[H] Límites: 10 MB, 40 MP y lado mayor de 4096 px tras el saneado."""

    def __init__(
        self,
        max_bytes: int = 10 * 1024 * 1024,
        max_pixels: int = 40_000_000,
        max_side: int = 4096,
        jpeg_quality: int = 88,
    ) -> None:
        self._max_bytes, self._max_pixels = max_bytes, max_pixels
        self._max_side, self._quality = max_side, jpeg_quality

    def sanitize(self, raw: bytes) -> SanitizedImage:
        if len(raw) > self._max_bytes:
            raise ImageTooLarge(f"La foto supera {self._max_bytes // (1024 * 1024)} MB")
        if not _is_allowed_signature(raw):
            raise UnsupportedImageType("Solo se aceptan fotos JPEG, PNG o WebP")
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                opened = Image.open(io.BytesIO(raw))
                # Se mira el tamaño declarado ANTES de decodificar: protege de "bombas".
                if opened.width * opened.height > self._max_pixels:
                    raise ImageTooLarge("La foto tiene demasiados píxeles")
                opened.load()  # decodificación completa: detecta archivos truncados o falsos
        except ImageTooLarge:
            raise
        except (
            OSError,
            SyntaxError,
            ValueError,
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
        ) as exc:
            raise InvalidImage("No pudimos leer la foto. Prueba con otra") from exc

        image: Image.Image = ImageOps.exif_transpose(
            opened
        )  # aplica la orientación antes de descartar EXIF
        if image.mode in ("RGBA", "LA", "P"):
            rgba = image.convert("RGBA")
            background = Image.new("RGB", rgba.size, (255, 255, 255))
            background.paste(rgba, mask=rgba.getchannel("A"))
            image = background
        else:
            image = image.convert("RGB")
        image.thumbnail((self._max_side, self._max_side), Image.Resampling.LANCZOS)

        out = io.BytesIO()
        # Recodificar sin pasar exif/icc/xmp elimina todos los metadatos, incluido el GPS.
        image.save(out, format="JPEG", quality=self._quality, optimize=True)
        content = out.getvalue()
        return SanitizedImage(
            content=content,
            mime_type="image/jpeg",
            width=image.width,
            height=image.height,
            sha256=hashlib.sha256(content).digest(),
            phash=_dhash(image),
        )

    def public_derivative(
        self, content: bytes, blur: Sequence[BlurRegion] = (), max_side: int = 1280
    ) -> SanitizedImage:
        """[H] Versión pública: lado mayor de 1280 px, WebP, sin metadatos y con las zonas borradas
        (ADR-0011). Parte del original ya saneado, así que no repite las comprobaciones de entrada.
        El borrado se hace a resolución completa, antes de reducir."""
        with Image.open(io.BytesIO(content)) as opened:
            image = opened.convert("RGB")
        _redact(image, blur)
        image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        image.save(out, format="WEBP", quality=80, method=4)
        webp = out.getvalue()
        return SanitizedImage(
            content=webp,
            mime_type="image/webp",
            width=image.width,
            height=image.height,
            sha256=hashlib.sha256(webp).digest(),
            phash=_dhash(image),
        )
