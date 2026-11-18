"""Subida real: saneado -> SeaweedFS (S3) -> registro en PostgreSQL, con imagen sintética."""

import io
import urllib.request
from collections.abc import Iterator
from uuid import UUID, uuid4

import pytest
from PIL import Image
from sqlalchemy import Engine, text

from ecovision.shared.infrastructure.config import get_settings
from ecovision.shared.infrastructure.media_repository_sql import SqlMediaRepository
from ecovision.shared.infrastructure.pillow_sanitizer import PillowSanitizer
from ecovision.shared.infrastructure.s3_storage import S3Storage
from ecovision.shared.kernel import SystemClock
from ecovision.shared.media import StoreUploadedImage
from tests.unit.test_image_sanitizer import jpeg_with_gps_and_orientation

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def storage() -> S3Storage:
    s = get_settings()
    store = S3Storage(
        s.s3_endpoint_url, s.s3_access_key.get_secret_value(), s.s3_secret_key.get_secret_value()
    )
    store.ensure_bucket(s.media_private_bucket)
    return store


@pytest.fixture
def stored(app_engine: Engine, storage: S3Storage) -> Iterator[tuple[UUID, str, str]]:
    bucket = get_settings().media_private_bucket
    with app_engine.begin() as conn:
        media_id = StoreUploadedImage(
            PillowSanitizer(), storage, SqlMediaRepository(conn), SystemClock(), bucket
        ).execute(jpeg_with_gps_and_orientation())
        key = conn.execute(
            text("SELECT object_key FROM media.media_objects WHERE id = :id"), {"id": media_id}
        ).scalar_one()
    yield media_id, bucket, key
    storage.delete(bucket, key)
    with app_engine.begin() as conn:
        conn.execute(text("DELETE FROM media.media_objects WHERE id = :id"), {"id": media_id})


def test_uploaded_photo_is_stored_sanitized_private_and_pending(
    stored: tuple[UUID, str, str], storage: S3Storage, app_engine: Engine
) -> None:
    media_id, bucket, key = stored
    content = storage.get(bucket, key)
    assert not Image.open(io.BytesIO(content)).getexif()  # el GPS no llegó al almacenamiento
    assert key.startswith("originals/") and key.endswith(f"{media_id}.jpg")

    with app_engine.connect() as conn:
        row = conn.execute(
            text("""SELECT visibility, moderation_status, size_bytes, width, height
                                   FROM media.media_objects WHERE id = :id"""),
            {"id": media_id},
        ).one()
    assert (row.visibility, row.moderation_status) == ("PRIVATE", "PENDING")
    assert row.size_bytes == len(content) and (row.width, row.height) == (60, 120)


def test_presigned_url_serves_the_object(stored: tuple[UUID, str, str], storage: S3Storage) -> None:
    _, bucket, key = stored
    url = storage.presigned_get_url(bucket, key, ttl_s=60)
    with urllib.request.urlopen(url, timeout=10) as response:  # noqa: S310 - URL local de test
        assert response.read() == storage.get(bucket, key)


def test_bucket_rejects_anonymous_reads(stored: tuple[UUID, str, str]) -> None:
    _, bucket, key = stored
    plain = f"{get_settings().s3_endpoint_url}/{bucket}/{key}"
    with pytest.raises(urllib.error.HTTPError) as exc:
        urllib.request.urlopen(plain, timeout=10)  # noqa: S310 - URL local de test
    assert exc.value.code == 403
    exc.value.close()


def test_tiles_bucket_is_public_read_only_with_range_support(storage: S3Storage) -> None:
    """ADR-0014: MapLibre lee el mapa base sin credenciales mediante peticiones range."""
    s = get_settings()
    storage.ensure_bucket(s.tiles_bucket)
    key = f"test/{uuid4()}.bin"
    storage.put(s.tiles_bucket, key, b"PMTiles\x03" + bytes(range(200)), "application/octet-stream")
    url = f"{s.s3_endpoint_url}/{s.tiles_bucket}/{key}"
    try:
        request = urllib.request.Request(url, headers={"Range": "bytes=0-7"})  # noqa: S310
        with urllib.request.urlopen(request, timeout=10) as response:  # noqa: S310 - local
            assert response.status == 206 and response.read() == b"PMTiles\x03"

        put = urllib.request.Request(f"{url}.intruso", data=b"x", method="PUT")  # noqa: S310
        with pytest.raises(urllib.error.HTTPError) as exc:
            urllib.request.urlopen(put, timeout=10)  # noqa: S310 - local
        assert exc.value.code == 403  # el anónimo no puede escribir
        exc.value.close()
    finally:
        storage.delete(s.tiles_bucket, key)


def test_public_media_bucket_is_anonymous_read_only_and_not_listable(storage: S3Storage) -> None:
    """ADR-0011: las versiones aprobadas se leen sin credenciales, pero no se enumeran ni se
    escriben."""
    s = get_settings()
    storage.ensure_bucket(s.media_public_bucket)
    key = f"test/{uuid4()}.webp"
    storage.put(s.media_public_bucket, key, b"RIFF0000WEBP", "image/webp")
    base = f"{s.s3_endpoint_url}/{s.media_public_bucket}"
    try:
        with urllib.request.urlopen(f"{base}/{key}", timeout=10) as response:  # noqa: S310
            assert response.status == 200
        for request in (
            urllib.request.Request(f"{base}/", method="GET"),  # noqa: S310 - listado
            urllib.request.Request(f"{base}/{key}.x", data=b"x", method="PUT"),  # noqa: S310
        ):
            with pytest.raises(urllib.error.HTTPError) as exc:
                urllib.request.urlopen(request, timeout=10)  # noqa: S310 - local
            assert exc.value.code == 403
            exc.value.close()
    finally:
        storage.delete(s.media_public_bucket, key)
