"""Moderación de fotos (ADR-0011) con dobles en memoria, y la versión pública con Pillow."""

import io
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

import pytest
from PIL import Image

from ecovision.shared.infrastructure.pillow_sanitizer import PillowSanitizer
from ecovision.shared.kernel import InvalidStatusTransition
from ecovision.shared.media import (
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
    def sanitize(self, raw: bytes) -> SanitizedImage:
        raise NotImplementedError

    def public_derivative(self, content: bytes) -> SanitizedImage:
        return SanitizedImage(b"webp:" + content, "image/webp", 1, 1, b"", 0)


@dataclass
class Repo:
    media: dict[UUID, MediaRecord] = field(default_factory=dict)
    withdrawn: list[UUID] = field(default_factory=list)

    def for_moderation(self, media_id: UUID) -> MediaRecord | None:
        return self.media.get(media_id)

    def set_moderation(self, media_id: UUID, status: str, actor_id: UUID, now: datetime) -> None:
        m = self.media[media_id]
        self.media[media_id] = MediaRecord(m.id, m.bucket, m.object_key, status, m.derivative)

    def add_public_derivative(
        self, derivative_id: UUID, parent_id: UUID, bucket: str, key: str, *a: Any
    ) -> None:
        m = self.media[parent_id]
        self.media[parent_id] = MediaRecord(
            m.id, m.bucket, m.object_key, m.moderation_status, (derivative_id, bucket, key)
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
