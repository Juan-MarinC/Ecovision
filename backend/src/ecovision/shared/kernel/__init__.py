"""Kernel compartido: tipos puros sin dependencias de frameworks (ARCHITECTURE §3.1)."""

from ecovision.shared.kernel.clock import Clock, SystemClock
from ecovision.shared.kernel.errors import DomainError, NotFoundError
from ecovision.shared.kernel.ids import new_id

__all__ = ["Clock", "DomainError", "NotFoundError", "SystemClock", "new_id"]
