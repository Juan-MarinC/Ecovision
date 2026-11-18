from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from ecovision.modules.validation.domain.model import (
    REPEAT_WINDOW,
    AlreadyValidatedRecently,
    TargetNotFound,
    TargetNotValidatable,
    TargetType,
    ValidationKind,
    check_submission,
)
from ecovision.shared.kernel import Clock, new_id


@dataclass(frozen=True, slots=True)
class Target:
    type: TargetType
    id: UUID
    validatable: bool  # RN-16: visible públicamente y no terminal


@dataclass(frozen=True, slots=True)
class NewValidation:
    id: UUID
    target: Target
    kind: ValidationKind
    media_id: UUID | None
    device_hash: bytes
    ip_hash: bytes | None
    created_at: datetime


@dataclass(frozen=True, slots=True)
class Summary:
    still_present: int
    appears_clean: int
    photos: int
    last_at: datetime | None


class TargetLookup(Protocol):
    """Lo que validation necesita de reports y monitoring (lo adapta el composition root)."""

    def find(self, target_type: TargetType, public_code: str) -> Target | None: ...


class ValidationRepository(Protocol):
    def lock_subject(self, device_hash: bytes, target_id: UUID) -> None:
        """Serializa los envíos del mismo dispositivo sobre el mismo objetivo (RN-15)."""
        ...

    def exists_since(
        self, device_hash: bytes, target_id: UUID, kind: ValidationKind, since: datetime
    ) -> bool: ...

    def add(self, validation: NewValidation) -> None: ...


class PhotoStore(Protocol):
    def store(self, raw: bytes) -> UUID: ...


@dataclass
class SubmitValidation:
    """RN-15..17. Nunca cambia el estado del objetivo (RN-13)."""

    targets: TargetLookup
    repo: ValidationRepository
    photos: PhotoStore
    clock: Clock

    def execute(
        self,
        target_type: TargetType,
        public_code: str,
        kind: ValidationKind,
        *,
        photo: bytes | None,
        device_hash: bytes | None,
        ip_hash: bytes | None,
    ) -> UUID:
        device = check_submission(kind, photo is not None, device_hash)
        target = self.targets.find(target_type, public_code)
        if target is None:
            raise TargetNotFound("No encontramos ese lugar")
        if not target.validatable:
            raise TargetNotValidatable("Este lugar ya no necesita confirmaciones")
        now = self.clock.now()
        self.repo.lock_subject(device, target.id)
        if self.repo.exists_since(device, target.id, kind, now - REPEAT_WINDOW):
            raise AlreadyValidatedRecently(
                "Ya nos contaste esto hoy. Gracias, puedes volver a confirmarlo mañana"
            )
        validation = NewValidation(
            id=new_id(),
            target=target,
            kind=kind,
            media_id=self.photos.store(photo) if photo is not None else None,  # RN-17
            device_hash=device,
            ip_hash=ip_hash,
            created_at=now,
        )
        self.repo.add(validation)
        return validation.id
