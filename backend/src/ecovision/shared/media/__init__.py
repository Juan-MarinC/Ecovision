"""Componente compartido de fotos (ARCHITECTURE §4, ADR-0011): saneado, almacenamiento privado y
registro. Reportes, validaciones e intervenciones lo usan; ninguno duplica esta lógica."""

from collections.abc import Sequence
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


class InvalidBlurRegion(DomainError):
    code = "INVALID_BLUR_REGION"


MAX_BLUR_REGIONS = 20  # [H] suficiente para una calle con varias personas y placas


@dataclass(frozen=True, slots=True)
class BlurRegion:
    """Zona a borrar en la versión pública (rostro, placa, interior de vivienda), en fracciones
    del ancho y el alto de la foto saneada (0 a 1): no depende de la resolución."""

    x: float
    y: float
    w: float
    h: float


def check_blur_regions(regions: Sequence[BlurRegion]) -> None:
    if len(regions) > MAX_BLUR_REGIONS:
        raise InvalidBlurRegion(f"Se pueden desenfocar hasta {MAX_BLUR_REGIONS} zonas por foto")
    for r in regions:
        inside = 0 <= r.x < 1 and 0 <= r.y < 1 and r.x + r.w <= 1 + 1e-6 and r.y + r.h <= 1 + 1e-6
        if not inside or r.w <= 0 or r.h <= 0:
            raise InvalidBlurRegion("Cada zona debe quedar dentro de la foto")


class ImageSanitizer(Protocol):
    def sanitize(self, raw: bytes) -> SanitizedImage: ...

    def public_derivative(self, content: bytes, blur: Sequence[BlurRegion] = ()) -> SanitizedImage:
        """Versión pública: más pequeña, WebP, sin metadatos y con las zonas borradas (ADR-0011)."""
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
    # Zonas ya borradas en esa versión; None = no se sabe (versión sin registro): no se republica.
    derivative_blur: tuple[BlurRegion, ...] | None = ()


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
        blur: Sequence[BlurRegion] = (),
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
    pública, con las zonas que el moderador marque borradas; aprobar de nuevo una ya publicada con
    zonas la reemplaza (p. ej., si una persona pide que la quiten). La versión nueva lleva las zonas
    de la anterior más las nuevas: se genera desde el original privado, que no tiene nada borrado, y
    volver a publicar nunca debe destapar lo que ya se borró. Rechazar una aprobada la retira.
    La autorización la aplica el composition root."""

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
        blur: Sequence[BlurRegion] = (),
    ) -> str:
        approve = decision is ModerationDecision.APPROVE
        if blur and not approve:
            raise InvalidBlurRegion("Las zonas a desenfocar solo se indican al aprobar")
        check_blur_regions(blur)
        media = self.repository.for_moderation(media_id)
        if media is None:
            raise MediaNotFound("No existe esa foto")
        target = "APPROVED" if approve else "REJECTED"
        republish = approve and media.moderation_status == "APPROVED" and bool(blur)
        if media.moderation_status == "REJECTED" or (
            media.moderation_status == target and not republish
        ):
            raise InvalidStatusTransition("Esta foto ya fue moderada con esa decisión")
        if approve and media.derivative is not None and media.derivative_blur is None:
            # Falla cerrada: sumar "ninguna" a una versión cuyas zonas no constan podría destapar
            # un rostro o una placa ya borrados.
            raise InvalidBlurRegion(
                "No consta qué zonas se borraron en la versión publicada: no se puede reemplazar"
            )
        now = self.clock.now()
        previous = media.derivative_blur or ()
        applied = tuple(dict.fromkeys((*previous, *blur)))  # anteriores + nuevas, sin repetir
        if approve:
            check_blur_regions(applied)
            image = self.sanitizer.public_derivative(
                self.storage.get(media.bucket, media.object_key), applied
            )
            derivative_id = new_id()
            key = f"photos/{now:%Y/%m}/{derivative_id}.webp"  # no adivinable (UUIDv7)
            self.storage.put(self.public_bucket, key, image.content, image.mime_type)
            self.repository.add_public_derivative(
                derivative_id, media.id, self.public_bucket, key, image, actor_id, now, applied
            )
        if media.derivative is not None:  # rechazo, o la versión anterior al volver a publicar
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
            after={
                "reason": (reason or "").strip()[:500] or None,
                # Fracciones de la foto, sin datos personales: las nuevas y todas las aplicadas.
                "blur_regions": [[r.x, r.y, r.w, r.h] for r in blur],
                "blur_regions_applied": [[r.x, r.y, r.w, r.h] for r in applied] if approve else [],
                "replaced_public_version": republish,
            },
        )
        return target
