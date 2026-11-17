"""Kernel compartido: tipos puros sin dependencias de frameworks (ARCHITECTURE §3.1)."""

from ecovision.shared.kernel.clock import Clock, SystemClock
from ecovision.shared.kernel.ids import new_id

__all__ = ["Clock", "SystemClock", "new_id"]
