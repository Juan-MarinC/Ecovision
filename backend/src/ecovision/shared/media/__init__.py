"""Componente compartido de fotos (ARCHITECTURE §4, ADR-0011): saneado, almacenamiento privado y
registro. Reportes, validaciones e intervenciones lo usan; ninguno duplica esta lógica."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from ecovision.shared.audit import AuditLog
from ecovision.shared.kernel import (
    Clock,
    DomainError,
    InvalidStatusTransition,
    NotFoundError,
    new_id,
)


class UnsupportedImageType(DomainError):
    code = "UNSUPPORTED_MEDIA_TYPE"


class ImageTooLarge(DomainError):
    code = "FILE_TOO_LARGE"


class InvalidImage(DomainError):
    code = "INVALID_IMAGE"


@dataclass(frozen=True, slots=True)
class SanitizedImage:
    """Imagen recodificada sin metadatos (EXIF/XMP/GPS). El original nunca se persiste (RN-25)."""

    content: bytes
    mime_type: str
    width: int
    height: int
    sha256: bytes
    phash: int  # dHash de 64 bits con signo (cabe en bigint) para detectar repetidas


class ImageSanitizer(Protocol):
    def sanitize(self, raw: bytes) -> SanitizedImage: ...

    def public_derivative(self, content: bytes) -> SanitizedImage:
        """Versión pública: más pequeña, WebP y sin metadatos (ADR-0011)."""
        ...


class ObjectStorage(Protocol):
    def put(self, bucket: str, key: str, content: bytes, content_type: str) -> None: ...

    def get(self, bucket: str, key: str) -> bytes: ...

    def delete(self, bucket: str, key: str) -> None: ...

    def presigned_get_url(self, bucket: str, key: str, ttl_s: int) -> str: ...


class MediaRepository(Protocol):
    def add_original(
        self, media_id: UUID, bucket: str, key: str, image: SanitizedImage, now: datetime
    ) -> None: ...


class ModerationDecision(StrEnum):
    APPROVE = "APPROVE"
    REJECT = "REJECT"


class MediaNotFound(NotFoundError):
    code = "NOT_FOUND"


@dataclass(frozen=True, slots=True)
class MediaRecord:
    id: UUID
    bucket: str
    object_key: str
    moderation_status: str  # PENDING | APPROVED | REJECTED
    derivative: tuple[UUID, str, str] | None  # (id, bucket, key) de la versión pública


class ModerationRepository(Protocol):
    def for_moderation(self, media_id: UUID) -> MediaRecord | None:
        """Solo originales; bloquea la fila hasta el fin de la transacción."""
        ...

    def set_moderation(
        self, media_id: UUID, status: str, actor_id: UUID, now: datetime
    ) -> None: ...

    def add_public_derivative(
        self,
        derivative_id: UUID,
        parent_id: UUID,
        bucket: str,
        key: str,
        image: SanitizedImage,
        actor_id: UUID,
        now: datetime,
    ) -> None: ...

    def withdraw_derivative(self, derivative_id: UUID, actor_id: UUID, now: datetime) -> None: ...


@dataclass
class StoreUploadedImage:
    sanitizer: ImageSanitizer
    storage: ObjectStorage
    repository: MediaRepository
    clock: Clock
    private_bucket: str

    def execute(self, raw: bytes) -> UUID:
        image = self.sanitizer.sanitize(raw)
        now, media_id = self.clock.now(), new_id()
        key = f"originals/{now:%Y/%m}/{media_id}.jpg"  # clave generada en el servidor
        # Primero el objeto y luego el registro: si falla la BD queda un objeto huérfano
        # (recuperable con limpieza), nunca un registro que apunte a una foto inexistente.
        self.storage.put(self.private_bucket, key, image.content, image.mime_type)
        self.repository.add_original(media_id, self.private_bucket, key, image, now)
        return media_id


@dataclass
class ModeratePhoto:
    """ADR-0011: una foto solo se publica cuando un moderador la aprueba. Aprobar genera la versión
    pública; rechazar una ya aprobada la retira. La autorización la aplica el composition root."""

    sanitizer: ImageSanitizer
    storage: ObjectStorage
    repository: ModerationRepository
    audit: AuditLog
    clock: Clock
    public_bucket: str

    def execute(
        self,
        media_id: UUID,
        decision: ModerationDecision,
        *,
        actor_id: UUID,
        reason: str | None = None,
    ) -> str:
        media = self.repository.for_moderation(media_id)
        if media is None:
            raise MediaNotFound("No existe esa foto")
        target = "APPROVED" if decision is ModerationDecision.APPROVE else "REJECTED"
        if media.moderation_status == target or media.moderation_status == "REJECTED":
            raise InvalidStatusTransition("Esta foto ya fue moderada con esa decisión")
        now = self.clock.now()
        if decision is ModerationDecision.APPROVE:
            image = self.sanitizer.public_derivative(
                self.storage.get(media.bucket, media.object_key)
            )
            derivative_id = new_id()
            key = f"photos/{now:%Y/%m}/{derivative_id}.webp"  # no adivinable (UUIDv7)
            self.storage.put(self.public_bucket, key, image.content, image.mime_type)
            self.repository.add_public_derivative(
                derivative_id, media.id, self.public_bucket, key, image, actor_id, now
            )
        elif media.derivative is not None:
            # Primero el registro (deja de listarse) y luego el objeto: si falla el borrado,
            # queda un objeto huérfano no enlazado, nunca una foto rechazada visible.
            self.repository.withdraw_derivative(media.derivative[0], actor_id, now)
            self.storage.delete(media.derivative[1], media.derivative[2])
        self.repository.set_moderation(media.id, target, actor_id, now)
        self.audit.record(
            action=f"MEDIA_{target}",
            actor_type="STAFF",
            actor_id=actor_id,
            resource_type="media",
            resource_id=media.id,
            after={"reason": (reason or "").strip()[:500] or None},
        )
        return target
