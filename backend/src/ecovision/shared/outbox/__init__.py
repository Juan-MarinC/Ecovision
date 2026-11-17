"""Outbox transaccional (ADR-0004). Sin dependencias de frameworks.

El evento se escribe en la MISMA transacción que el cambio de negocio; un worker lo entrega
después con reintentos. La entrega es "al menos una vez": los handlers deben ser idempotentes
(usar `event_id` para descartar repetidos).
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

from ecovision.shared.kernel import new_id


@dataclass(frozen=True, slots=True)
class OutboxEvent:
    event_type: str
    aggregate_type: str
    aggregate_id: UUID
    payload: Mapping[str, Any]
    occurred_at: datetime
    schema_version: int = 1
    event_id: UUID = field(default_factory=new_id)


class OutboxWriter(Protocol):
    def add(self, event: OutboxEvent) -> None: ...


Handler = Callable[[OutboxEvent], None]


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """[H] Reintentos con espera exponencial; tras `max_attempts` el evento queda para revisión."""

    max_attempts: int = 8
    base_delay: timedelta = timedelta(seconds=10)
    max_delay: timedelta = timedelta(hours=1)

    def delay_after(self, attempts: int) -> timedelta:
        return min(self.base_delay * (1 << (attempts - 1)), self.max_delay)
