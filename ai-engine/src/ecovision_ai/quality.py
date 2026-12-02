"""Calidad de la foto con Pillow (ARCHITECTURE §8): nitidez, brillo y tamaño. Sin modelos."""

from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageFilter, ImageStat, UnidentifiedImageError

# [H] Umbrales iniciales, sin calibrar con fotos reales: revisarlos con las del piloto.
BLUR_MIN = 100.0  # varianza del Laplaciano, medida sobre la foto reducida a MEASURE_SIDE
DARK_MAX = 0.25
OVEREXPOSED_MIN = 0.92
SMALL_SIDE = 480
MAX_PIXELS = 40_000_000  # el mismo tope que el saneado del backend
MEASURE_SIDE = 800  # todas las fotos se miden a la misma escala

_LAPLACIAN = ImageFilter.Kernel((3, 3), (0, 1, 0, 1, -4, 1, 0, 1, 0), scale=1, offset=128)


class UnreadableImage(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Quality:
    blur_score: float
    brightness: float  # 0 = negro, 1 = blanco
    width: int
    height: int
    issues: tuple[str, ...]  # BLURRY, DARK, OVEREXPOSED, SMALL

    @property
    def acceptable(self) -> bool:
        return not self.issues


def measure(content: bytes) -> Quality:
    try:
        with Image.open(BytesIO(content)) as img:
            width, height = img.size
            if width * height > MAX_PIXELS:  # antes de decodificar: evita bombas de descompresión
                raise UnreadableImage("La imagen es demasiado grande")
            gray = img.convert("L")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise UnreadableImage("No se pudo leer la imagen") from exc
    gray.thumbnail((MEASURE_SIDE, MEASURE_SIDE))
    blur = ImageStat.Stat(gray.filter(_LAPLACIAN)).var[0]
    brightness = ImageStat.Stat(gray).mean[0] / 255
    checks = (
        ("BLURRY", blur < BLUR_MIN),
        ("DARK", brightness < DARK_MAX),
        ("OVEREXPOSED", brightness > OVEREXPOSED_MIN),
        ("SMALL", min(width, height) < SMALL_SIDE),
    )
    return Quality(
        round(blur, 1), round(brightness, 3), width, height, tuple(n for n, bad in checks if bad)
    )
