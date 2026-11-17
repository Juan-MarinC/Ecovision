"""Componente compartido de fotos (ARCHITECTURE §4, ADR-0011): saneado, almacenamiento privado y
registro. Reportes, validaciones e intervenciones lo usan; ninguno duplica esta lógica."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from ecovision.shared.kernel import Clock, DomainError, new_id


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


class ObjectStorage(Protocol):
    def put(self, bucket: str, key: str, content: bytes, content_type: str) -> None: ...

    def presigned_get_url(self, bucket: str, key: str, ttl_s: int) -> str: ...


class MediaRepository(Protocol):
    def add_original(
        self, media_id: UUID, bucket: str, key: str, image: SanitizedImage, now: datetime
    ) -> None: ...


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
