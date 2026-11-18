"""Kernel compartido: tipos puros sin dependencias de frameworks (ARCHITECTURE §3.1)."""

from ecovision.shared.kernel.clock import Clock, SystemClock
from ecovision.shared.kernel.errors import (
    DomainError,
    InvalidStatusTransition,
    NotFoundError,
    VersionConflict,
)
from ecovision.shared.kernel.ids import new_id

__all__ = [
    "Clock",
    "DomainError",
    "InvalidStatusTransition",
    "NotFoundError",
    "SystemClock",
    "VersionConflict",
    "new_id",
]
