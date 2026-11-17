from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from ecovision.modules.identity.domain.model import Email, RoleAssignment


@dataclass(frozen=True, slots=True)
class StaffUserRecord:
    id: UUID
    email: str
    password_hash: str
    active: bool
    failed_logins: int
    locked_until: datetime | None


@dataclass(frozen=True, slots=True)
class SessionRecord:
    id: UUID
    user_id: UUID
    email: str
    user_active: bool
    csrf_token_hash: bytes
    last_seen_at: datetime
    expires_at: datetime
    revoked: bool


class StaffUserRepository(Protocol):
    def by_email(self, email: Email, *, for_update: bool = False) -> StaffUserRecord | None:
        """`for_update` bloquea la fila hasta el fin de la transacción: serializa los intentos
        de login contra una misma cuenta para que el contador de fallos no pierda incrementos."""
        ...

    def add(
        self,
        user_id: UUID,
        email: Email,
        password_hash: str,
        display_name: str | None,
        now: datetime,
    ) -> None: ...

    def record_login_failure(
        self, user_id: UUID, failures: int, locked_until: datetime | None
    ) -> None: ...

    def record_login_success(self, user_id: UUID, now: datetime, new_hash: str | None) -> None: ...

    def active_assignments(self, user_id: UUID) -> tuple[RoleAssignment, ...]: ...

    def add_assignment(
        self, user_id: UUID, assignment: RoleAssignment, granted_by: UUID | None, now: datetime
    ) -> None: ...


class SessionRepository(Protocol):
    def add(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        token_hash: bytes,
        csrf_token_hash: bytes,
        now: datetime,
        expires_at: datetime,
        ip_hash: bytes | None,
        user_agent: str | None,
    ) -> None: ...

    def by_token_hash(self, token_hash: bytes) -> SessionRecord | None: ...

    def touch(self, session_id: UUID, now: datetime) -> None: ...

    def revoke(self, session_id: UUID, now: datetime) -> None: ...


class PasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...

    def verify(self, password_hash: str | None, password: str) -> bool:
        """Con `password_hash=None` verifica contra un hash ficticio y devuelve False: así el
        tiempo de respuesta no revela si el correo existe."""
        ...

    def needs_rehash(self, password_hash: str) -> bool: ...
