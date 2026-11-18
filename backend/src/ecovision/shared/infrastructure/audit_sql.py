import json
from typing import Any
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.shared.audit import ActorType
from ecovision.shared.infrastructure.observability import request_id_var


class SqlAuditLog:
    """Escribe en audit.audit_log dentro de la transacción del caso de uso (todo o nada)."""

    def __init__(self, connection: Connection, request_id: str | None = None) -> None:
        self._conn = connection
        self._request_id = request_id or request_id_var.get()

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
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO audit.audit_log
                      (actor_type, actor_id, action, resource_type, resource_id, after,
                       request_id, ip_hash)
                    VALUES (:actor_type, :actor_id, :action, :rtype, :rid,
                            CAST(:after AS jsonb), :request_id, :ip)"""),
            {
                "actor_type": actor_type,
                "actor_id": actor_id,
                "action": action,
                "rtype": resource_type,
                "rid": resource_id,
                "after": json.dumps(after) if after is not None else None,
                "request_id": self._request_id,
                "ip": ip_hash,
            },
        )
