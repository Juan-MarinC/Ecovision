"""Saneado de fotos con imágenes sintéticas generadas en memoria (sin datos reales)."""

import io

import pytest
from PIL import ExifTags, Image

from ecovision.shared.infrastructure.pillow_sanitizer import PillowSanitizer
from ecovision.shared.media import ImageTooLarge, InvalidImage, UnsupportedImageType


def jpeg_with_gps_and_orientation(width: int = 120, height: int = 60) -> bytes:
    image = Image.new("RGB", (width, height), (40, 120, 60))
    for x in range(0, width, 7):  # algo de textura para el hash perceptual
        image.putpixel((x, x % height), (250, 250, 250))
    exif = Image.Exif()
    exif[ExifTags.Base.Orientation] = 6  # "girar 90°": la foto se tomó con el móvil vertical
    exif[ExifTags.Base.Make] = "TelefonoDePrueba"
    gps = exif.get_ifd(ExifTags.IFD.GPSInfo)
    gps[ExifTags.GPS.GPSLatitudeRef] = "N"
    gps[ExifTags.GPS.GPSLatitude] = (6.0, 18.0, 32.0)
    gps[ExifTags.GPS.GPSLongitudeRef] = "W"
    gps[ExifTags.GPS.GPSLongitude] = (75.0, 34.0, 5.0)
    out = io.BytesIO()
    image.save(out, format="JPEG", exif=exif)
    return out.getvalue()


def test_fixture_really_contains_gps_metadata() -> None:
    exif = Image.open(io.BytesIO(jpeg_with_gps_and_orientation())).getexif()
    assert exif.get_ifd(ExifTags.IFD.GPSInfo), "el test no probaría nada sin GPS de entrada"


def test_sanitize_removes_all_metadata_and_applies_orientation() -> None:
    result = PillowSanitizer().sanitize(jpeg_with_gps_and_orientation(120, 60))
    out = Image.open(io.BytesIO(result.content))
    assert out.format == "JPEG" and result.mime_type == "image/jpeg"
    assert not out.getexif()  # sin EXIF: ni GPS, ni marca del teléfono, ni orientación
    assert b"Exif" not in result.content and b"TelefonoDePrueba" not in result.content
    assert (result.width, result.height) == out.size == (60, 120)  # girada antes de descartar
    assert len(result.sha256) == 32


def test_png_with_transparency_becomes_rgb_jpeg() -> None:
    buf = io.BytesIO()
    Image.new("RGBA", (30, 30), (255, 0, 0, 0)).save(buf, format="PNG")
    result = PillowSanitizer().sanitize(buf.getvalue())
    assert Image.open(io.BytesIO(result.content)).mode == "RGB"


def test_large_images_are_downscaled() -> None:
    buf = io.BytesIO()
    Image.new("RGB", (5000, 1000)).save(buf, format="PNG")
    result = PillowSanitizer(max_side=4096).sanitize(buf.getvalue())
    assert max(result.width, result.height) == 4096


def test_non_images_and_spoofed_files_are_rejected() -> None:
    with pytest.raises(UnsupportedImageType):
        PillowSanitizer().sanitize(b"<script>alert(1)</script>")
    with pytest.raises(InvalidImage):  # firma JPEG válida, contenido truncado
        PillowSanitizer().sanitize(jpeg_with_gps_and_orientation()[:200])


def test_size_and_pixel_limits() -> None:
    raw = jpeg_with_gps_and_orientation(20, 20)
    with pytest.raises(ImageTooLarge):
        PillowSanitizer(max_bytes=100).sanitize(raw)
    with pytest.raises(ImageTooLarge):
        PillowSanitizer(max_pixels=399).sanitize(raw)  # 20 x 20 = 400 píxeles


def test_perceptual_hash_matches_near_duplicates_only() -> None:
    sanitizer = PillowSanitizer()
    original = sanitizer.sanitize(jpeg_with_gps_and_orientation())
    recompressed = sanitizer.sanitize(original.content)  # misma foto, recomprimida
    buf = io.BytesIO()
    Image.linear_gradient("L").convert("RGB").save(buf, format="PNG")
    different = sanitizer.sanitize(buf.getvalue())

    def distance(a: int, b: int) -> int:
        return bin((a ^ b) & (2**64 - 1)).count("1")

    assert distance(original.phash, recompressed.phash) <= 4
    assert distance(original.phash, different.phash) > 10
    assert -(2**63) <= original.phash < 2**63  # cabe en bigint de PostgreSQL
