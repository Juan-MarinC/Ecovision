"""Puerto de auditoría append-only (ARCHITECTURE §9). Sin dependencias de frameworks."""

from typing import Any, Literal, Protocol
from uuid import UUID

ActorType = Literal["SYSTEM", "STAFF", "REPORTER"]


class AuditLog(Protocol):
    def record(
        self,
        *,
        action: str,
        actor_type: ActorType,
        actor_id: UUID | None = None,
        resource_type: str | None = None,
        resource_id: UUID | None = None,
        after: dict[str, Any] | None = None,
        ip_hash: bytes | None = None,
    ) -> None: ...
