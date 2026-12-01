"""Moderación de fotos (ADR-0011) con dobles en memoria, y la versión pública con Pillow."""

import io
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

import pytest
from PIL import Image, ImageStat

from ecovision.shared.infrastructure.pillow_sanitizer import PillowSanitizer
from ecovision.shared.kernel import InvalidStatusTransition
from ecovision.shared.media import (
    BlurRegion,
    InvalidBlurRegion,
    MediaNotFound,
    MediaRecord,
    ModeratePhoto,
    ModerationDecision,
    SanitizedImage,
)
from tests.unit.test_image_sanitizer import jpeg_with_gps_and_orientation
from tests.unit.test_moderation import Audit, Clock


def test_public_derivative_is_small_webp_without_metadata() -> None:
    sanitizer = PillowSanitizer()
    original = sanitizer.sanitize(jpeg_with_gps_and_orientation(3000, 1500)).content
    public = sanitizer.public_derivative(original)
    assert public.mime_type == "image/webp" and max(public.width, public.height) == 1280
    with Image.open(io.BytesIO(public.content)) as image:
        assert image.format == "WEBP" and not image.getexif()


class Storage:
    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], bytes] = {}

    def put(self, bucket: str, key: str, content: bytes, content_type: str) -> None:
        self.objects[bucket, key] = content

    def get(self, bucket: str, key: str) -> bytes:
        return self.objects[bucket, key]

    def delete(self, bucket: str, key: str) -> None:
        del self.objects[bucket, key]

    def presigned_get_url(self, bucket: str, key: str, ttl_s: int) -> str:
        raise NotImplementedError


class Sanitizer:
    def __init__(self) -> None:
        self.blurs: list[tuple[BlurRegion, ...]] = []

    def sanitize(self, raw: bytes) -> SanitizedImage:
        raise NotImplementedError

    def public_derivative(self, content: bytes, blur: Any = ()) -> SanitizedImage:
        self.blurs.append(tuple(blur))
        return SanitizedImage(b"webp:" + content, "image/webp", 1, 1, b"", 0)


@dataclass
class Repo:
    media: dict[UUID, MediaRecord] = field(default_factory=dict)
    withdrawn: list[UUID] = field(default_factory=list)

    def for_moderation(self, media_id: UUID) -> MediaRecord | None:
        return self.media.get(media_id)

    def set_moderation(self, media_id: UUID, status: str, actor_id: UUID, now: datetime) -> None:
        m = self.media[media_id]
        self.media[media_id] = MediaRecord(
            m.id, m.bucket, m.object_key, status, m.derivative, m.derivative_blur
        )

    def add_public_derivative(
        self,
        derivative_id: UUID,
        parent_id: UUID,
        bucket: str,
        key: str,
        image: Any,
        actor: Any,
        now: Any,
        blur: Any = (),
    ) -> None:
        m = self.media[parent_id]
        self.media[parent_id] = MediaRecord(
            m.id, m.bucket, m.object_key, m.moderation_status, (derivative_id, bucket, key), blur
        )

    def withdraw_derivative(self, derivative_id: UUID, actor_id: UUID, now: datetime) -> None:
        self.withdrawn.append(derivative_id)


def test_approve_publishes_and_reject_withdraws() -> None:
    storage, repo, audit = Storage(), Repo(), Audit()
    mid = uuid4()
    storage.put("private", "o.jpg", b"jpeg", "image/jpeg")
    repo.media[mid] = MediaRecord(mid, "private", "o.jpg", "PENDING", None)
    moderate = ModeratePhoto(Sanitizer(), storage, repo, audit, Clock(), "public")
    actor = uuid4()

    assert moderate.execute(mid, ModerationDecision.APPROVE, actor_id=actor) == "APPROVED"
    derivative = repo.media[mid].derivative
    assert derivative is not None and storage.objects["public", derivative[2]] == b"webp:jpeg"
    with pytest.raises(InvalidStatusTransition):  # ya aprobada
        moderate.execute(mid, ModerationDecision.APPROVE, actor_id=actor)

    assert moderate.execute(mid, ModerationDecision.REJECT, actor_id=actor) == "REJECTED"
    assert repo.withdrawn == [derivative[0]] and ("public", derivative[2]) not in storage.objects
    with pytest.raises(InvalidStatusTransition):  # rechazada es definitiva
        moderate.execute(mid, ModerationDecision.APPROVE, actor_id=actor)
    assert audit.actions == ["MEDIA_APPROVED", "MEDIA_REJECTED"]
    with pytest.raises(MediaNotFound):
        moderate.execute(uuid4(), ModerationDecision.APPROVE, actor_id=actor)


def checkerboard(width: int = 800, height: int = 600, cell: int = 4) -> bytes:
    """Textura fina en toda la foto: si una zona conserva detalle, se nota en su desviación."""
    image = Image.new("L", (width, height))
    image.putdata(
        [255 * (((x // cell) + (y // cell)) % 2) for y in range(height) for x in range(width)]
    )
    out = io.BytesIO()
    image.convert("RGB").save(out, format="JPEG", quality=95)
    return out.getvalue()


def test_blurred_zones_lose_all_detail_and_the_rest_is_untouched() -> None:
    sanitizer = PillowSanitizer()
    original = sanitizer.sanitize(checkerboard()).content
    zone = BlurRegion(0.25, 0.25, 0.5, 0.5)  # píxeles 200-600 x 150-450
    public = sanitizer.public_derivative(original, [zone])
    with Image.open(io.BytesIO(public.content)) as image:
        gray = image.convert("L")
        inside = ImageStat.Stat(gray.crop((260, 210, 540, 390))).stddev[0]
        outside = ImageStat.Stat(gray.crop((10, 10, 150, 120))).stddev[0]
    assert inside < 4, f"la zona conserva detalle (desviación {inside:.1f})"
    assert outside > 80, "fuera de la zona la foto no debe cambiar"


def test_republishing_with_new_zones_replaces_the_public_version() -> None:
    storage, repo, audit, sanitizer = Storage(), Repo(), Audit(), Sanitizer()
    mid, actor = uuid4(), uuid4()
    storage.put("private", "o.jpg", b"jpeg", "image/jpeg")
    repo.media[mid] = MediaRecord(mid, "private", "o.jpg", "PENDING", None)
    moderate = ModeratePhoto(sanitizer, storage, repo, audit, Clock(), "public")
    face = BlurRegion(0.1, 0.2, 0.1, 0.15)

    moderate.execute(mid, ModerationDecision.APPROVE, actor_id=actor)
    first = repo.media[mid].derivative
    # Alguien pide que quiten su rostro de una foto ya publicada: se publica otra versión.
    assert moderate.execute(mid, ModerationDecision.APPROVE, actor_id=actor, blur=[face]) == (
        "APPROVED"
    )
    second = repo.media[mid].derivative
    assert first and second and first[2] != second[2]
    assert repo.withdrawn == [first[0]] and ("public", first[2]) not in storage.objects
    assert ("public", second[2]) in storage.objects and sanitizer.blurs == [(), (face,)]
    assert audit.actions == ["MEDIA_APPROVED", "MEDIA_APPROVED"]
    with pytest.raises(InvalidStatusTransition):  # aprobar otra vez sin zonas no cambia nada
        moderate.execute(mid, ModerationDecision.APPROVE, actor_id=actor)


@pytest.mark.parametrize(
    ("decision", "zones"),
    [
        (ModerationDecision.REJECT, [BlurRegion(0.1, 0.1, 0.2, 0.2)]),  # solo al aprobar
        (ModerationDecision.APPROVE, [BlurRegion(0.8, 0.1, 0.3, 0.2)]),  # se sale por la derecha
        (ModerationDecision.APPROVE, [BlurRegion(0.1, 0.1, 0.0, 0.2)]),  # sin ancho
        (ModerationDecision.APPROVE, [BlurRegion(0.0, 0.0, 0.01, 0.01)] * 21),  # demasiadas
    ],
)
def test_invalid_zones_are_rejected_before_touching_anything(
    decision: ModerationDecision, zones: list[BlurRegion]
) -> None:
    storage, repo = Storage(), Repo()
    mid = uuid4()
    storage.put("private", "o.jpg", b"jpeg", "image/jpeg")
    repo.media[mid] = MediaRecord(mid, "private", "o.jpg", "PENDING", None)
    moderate = ModeratePhoto(Sanitizer(), storage, repo, Audit(), Clock(), "public")
    with pytest.raises(InvalidBlurRegion):
        moderate.execute(mid, decision, actor_id=uuid4(), blur=zones)
    assert list(storage.objects) == [("private", "o.jpg")]
    assert repo.media[mid].moderation_status == "PENDING"


def test_republishing_never_uncovers_zones_already_blurred() -> None:
    """Revisión de seguridad: la versión nueva sale del original privado (sin nada borrado). Si solo
    llevara las zonas nuevas, el rostro borrado en la versión anterior volvería a verse."""
    storage, repo, sanitizer = Storage(), Repo(), Sanitizer()
    mid, actor = uuid4(), uuid4()
    storage.put("private", "o.jpg", b"jpeg", "image/jpeg")
    repo.media[mid] = MediaRecord(mid, "private", "o.jpg", "PENDING", None)
    moderate = ModeratePhoto(sanitizer, storage, repo, Audit(), Clock(), "public")
    face, plate = BlurRegion(0.1, 0.1, 0.1, 0.1), BlurRegion(0.6, 0.7, 0.2, 0.08)

    moderate.execute(mid, ModerationDecision.APPROVE, actor_id=actor, blur=[face])
    moderate.execute(mid, ModerationDecision.APPROVE, actor_id=actor, blur=[plate])
    assert sanitizer.blurs == [(face,), (face, plate)]
    assert repo.media[mid].derivative_blur == (face, plate)
    moderate.execute(mid, ModerationDecision.APPROVE, actor_id=actor, blur=[plate])  # repetida
    assert repo.media[mid].derivative_blur == (face, plate)

    many = [BlurRegion(0.0, i / 40, 0.01, 0.01) for i in range(19)]
    with pytest.raises(InvalidBlurRegion):  # 2 anteriores + 19 nuevas superan el máximo
        moderate.execute(mid, ModerationDecision.APPROVE, actor_id=actor, blur=many)
    assert repo.media[mid].derivative_blur == (face, plate)  # nada cambió


def test_a_public_version_without_zone_record_is_never_replaced() -> None:
    """Revisión de seguridad: una versión anterior al registro de zonas (NULL) podría tener rostros
    borrados que no constan. Se falla cerrado: no se republica; retirarla sí se puede."""
    storage, repo, audit = Storage(), Repo(), Audit()
    mid, actor = uuid4(), uuid4()
    storage.put("private", "o.jpg", b"jpeg", "image/jpeg")
    storage.put("public", "old.webp", b"webp", "image/webp")
    repo.media[mid] = MediaRecord(
        mid, "private", "o.jpg", "APPROVED", (uuid4(), "public", "old.webp"), None
    )
    moderate = ModeratePhoto(Sanitizer(), storage, repo, audit, Clock(), "public")
    with pytest.raises(InvalidBlurRegion):
        moderate.execute(
            mid, ModerationDecision.APPROVE, actor_id=actor, blur=[BlurRegion(0.1, 0.1, 0.2, 0.2)]
        )
    assert (
        set(storage.objects) == {("private", "o.jpg"), ("public", "old.webp")} and not audit.actions
    )
    assert moderate.execute(mid, ModerationDecision.REJECT, actor_id=actor) == "REJECTED"
