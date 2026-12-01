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
    mfa_secret_enc: bytes | None = None
    mfa_last_step: int | None = None
    password_change_required: bool = False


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
    mfa_verified: bool = False  # esta sesión pasó el segundo factor
    password_change_required: bool = False  # entró con una contraseña temporal


@dataclass(frozen=True, slots=True)
class AssignmentView:
    id: UUID
    assignment: RoleAssignment
    territory_name: str | None
    organization_name: str | None


@dataclass(frozen=True, slots=True)
class StaffMember:
    """Vista del personal para el panel: sin hashes ni secretos."""

    id: UUID
    email: str
    display_name: str | None
    active: bool
    mfa_enabled: bool
    password_change_required: bool
    created_at: datetime
    last_login_at: datetime | None
    assignments: tuple[AssignmentView, ...]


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
        password_change_required: bool = False,
    ) -> None: ...

    def record_login_failure(
        self, user_id: UUID, failures: int, locked_until: datetime | None
    ) -> None: ...

    def record_login_success(self, user_id: UUID, now: datetime, new_hash: str | None) -> None: ...

    def active_assignments(self, user_id: UUID) -> tuple[RoleAssignment, ...]: ...

    def add_assignment(
        self, user_id: UUID, assignment: RoleAssignment, granted_by: UUID | None, now: datetime
    ) -> UUID: ...

    # --- Gestión del personal (ADMIN) ---
    def by_id(self, user_id: UUID, *, for_update: bool = False) -> StaffUserRecord | None: ...

    def list_staff(self) -> list[StaffMember]: ...

    def active_assignment(self, user_id: UUID, assignment_id: UUID) -> RoleAssignment | None: ...

    def revoke_assignment(self, assignment_id: UUID, now: datetime) -> None: ...

    def active_admin_ids(self) -> set[UUID]:
        """Personas activas con un rol ADMIN vigente (bloquea sus filas)."""
        ...

    def set_active(self, user_id: UUID, active: bool) -> None: ...

    def set_password(self, user_id: UUID, password_hash: str, change_required: bool) -> None:
        """Además desbloquea la cuenta (contador de fallos a cero)."""
        ...

    # --- Segundo factor (TOTP) ---
    def mfa_state(self, user_id: UUID) -> tuple[bytes | None, bytes | None, int | None]:
        """(secreto cifrado, secreto pendiente cifrado, último paso usado), bloqueando la fila."""
        ...

    def set_mfa_pending(self, user_id: UUID, encrypted: bytes) -> None: ...

    def enable_mfa(self, user_id: UUID, encrypted: bytes, step: int) -> None: ...

    def record_mfa_step(self, user_id: UUID, step: int) -> None: ...

    def reset_mfa(self, email: Email) -> UUID | None: ...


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
        mfa_verified: bool = False,
    ) -> None: ...

    def by_token_hash(self, token_hash: bytes) -> SessionRecord | None: ...

    def touch(self, session_id: UUID, now: datetime) -> None: ...

    def revoke(self, session_id: UUID, now: datetime) -> None: ...

    def mark_mfa_verified(self, session_id: UUID) -> None: ...

    def revoke_all_except(self, user_id: UUID, keep: UUID | None, now: datetime) -> None:
        """Cierra las demás sesiones de la persona (al activar o quitar el TOTP)."""
        ...


class PasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...

    def verify(self, password_hash: str | None, password: str) -> bool:
        """Con `password_hash=None` verifica contra un hash ficticio y devuelve False: así el
        tiempo de respuesta no revela si el correo existe."""
        ...

    def needs_rehash(self, password_hash: str) -> bool: ...


class SecretCipher(Protocol):
    def encrypt(self, plain: bytes, context: bytes) -> bytes: ...

    def decrypt(self, blob: bytes, context: bytes) -> bytes: ...
