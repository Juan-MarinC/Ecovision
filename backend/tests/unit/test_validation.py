"""Validaciones ciudadanas con dobles en memoria (RN-15..17)."""

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4

import pytest

from ecovision.modules.validation.application.use_cases import (
    NewValidation,
    SubmitValidation,
    Target,
)
from ecovision.modules.validation.domain.model import (
    AlreadyValidatedRecently,
    InvalidValidation,
    TargetNotFound,
    TargetNotValidatable,
    TargetType,
    ValidationKind,
)
from tests.unit.test_moderation import Clock

K = ValidationKind


@dataclass
class Targets:
    target: Target | None

    def find(self, target_type: TargetType, public_code: str) -> Target | None:
        return self.target


@dataclass
class Repo:
    saved: list[NewValidation] = field(default_factory=list)
    locks: int = 0

    def lock_subject(self, device_hash: bytes, target_id: UUID) -> None:
        self.locks += 1

    def exists_since(
        self, device_hash: bytes, target_id: UUID, kind: ValidationKind, since: datetime
    ) -> bool:
        return any(
            v.device_hash == device_hash
            and v.target.id == target_id
            and v.kind is kind
            and v.created_at >= since
            for v in self.saved
        )

    def add(self, validation: NewValidation) -> None:
        self.saved.append(validation)


class Photos:
    def store(self, raw: bytes) -> UUID:
        return uuid4()


def submit(
    repo: Repo,
    kind: ValidationKind,
    *,
    target: Target | None = None,
    device: bytes | None = b"dev-1",
    photo: bytes | None = None,
) -> UUID:
    found = target or Target(TargetType.REPORT, UUID(int=1), True)
    return SubmitValidation(Targets(found), repo, Photos(), Clock()).execute(
        TargetType.REPORT, "EV-00000000", kind, photo=photo, device_hash=device, ip_hash=None
    )


def test_one_per_device_target_and_kind_within_the_window() -> None:
    repo = Repo()
    submit(repo, K.STILL_PRESENT)
    with pytest.raises(AlreadyValidatedRecently):  # RN-15
        submit(repo, K.STILL_PRESENT)
    submit(repo, K.APPEARS_CLEAN)  # otro tipo: permitido
    submit(repo, K.STILL_PRESENT, device=b"dev-2")  # otro dispositivo: permitido
    assert (len(repo.saved), repo.locks) == (3, 4)


def test_photo_device_and_target_rules() -> None:
    repo = Repo()
    with pytest.raises(InvalidValidation):
        submit(repo, K.PHOTO_ONLY)  # sin foto
    with pytest.raises(InvalidValidation):
        submit(repo, K.STILL_PRESENT, device=None)  # RN-15 exige dispositivo
    with pytest.raises(TargetNotValidatable):  # RN-16
        submit(repo, K.STILL_PRESENT, target=Target(TargetType.REPORT, uuid4(), False))
    with pytest.raises(TargetNotFound):
        SubmitValidation(Targets(None), repo, Photos(), Clock()).execute(
            TargetType.CRITICAL_POINT,
            "PC-X",
            K.STILL_PRESENT,
            photo=None,
            device_hash=b"d",
            ip_hash=None,
        )
    submit(repo, K.PHOTO_ONLY, photo=b"jpeg")
    assert repo.saved[-1].media_id is not None  # RN-17: pasa por la tubería de media
