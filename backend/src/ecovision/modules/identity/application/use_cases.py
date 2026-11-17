import hashlib
import hmac
import secrets
from dataclasses import dataclass
from uuid import UUID

from ecovision.modules.identity.application.ports import (
    PasswordHasher,
    SessionRepository,
    StaffUserRepository,
)
from ecovision.modules.identity.domain.model import (
    CsrfCheckFailed,
    Email,
    EmailAlreadyRegistered,
    InvalidCredentials,
    InvalidEmail,
    LockoutPolicy,
    NotAuthenticated,
    Principal,
    RoleAssignment,
    SessionPolicy,
    validate_new_password,
)
from ecovision.shared.audit import AuditLog
from ecovision.shared.kernel import Clock, new_id


def token_hash(token: str) -> bytes:
    # Los tokens son aleatorios de 256 bits: un hash rápido basta (no son contraseñas).
    return hashlib.sha256(token.encode()).digest()


@dataclass(frozen=True, slots=True)
class AuthenticatedSession:
    session_id: UUID
    principal: Principal


@dataclass(frozen=True, slots=True)
class LoginResult:
    session_token: str
    csrf_token: str
    session: AuthenticatedSession


@dataclass
class CreateStaffUser:
    users: StaffUserRepository
    hasher: PasswordHasher
    audit: AuditLog
    clock: Clock

    def execute(
        self,
        email: str,
        password: str,
        display_name: str | None,
        assignment: RoleAssignment,
        granted_by: UUID | None = None,
    ) -> UUID:
        parsed = Email(email)
        validate_new_password(password, parsed)
        if self.users.by_email(parsed) is not None:
            raise EmailAlreadyRegistered("Ya existe un usuario con ese correo")
        now, user_id = self.clock.now(), new_id()
        self.users.add(user_id, parsed, self.hasher.hash(password), display_name, now)
        self.users.add_assignment(user_id, assignment, granted_by, now)
        self.audit.record(
            action="USER_CREATED",
            actor_type="STAFF" if granted_by else "SYSTEM",
            actor_id=granted_by,
            resource_type="user",
            resource_id=user_id,
            after={
                "role": assignment.role.value,
                "territory_id": str(assignment.territory_id) if assignment.territory_id else None,
            },
        )
        return user_id


@dataclass
class Login:
    users: StaffUserRepository
    sessions: SessionRepository
    hasher: PasswordHasher
    audit: AuditLog
    clock: Clock
    lockout: LockoutPolicy = LockoutPolicy()
    session_policy: SessionPolicy = SessionPolicy()

    def execute(
        self, email: str, password: str, ip_hash: bytes | None, user_agent: str | None
    ) -> LoginResult:
        now = self.clock.now()
        try:
            user = self.users.by_email(Email(email), for_update=True)
        except InvalidEmail:
            user = None

        # Siempre se verifica un hash (real o ficticio) para no filtrar por tiempo qué existe.
        password_ok = self.hasher.verify(user.password_hash if user else None, password)
        if user is None:
            self.audit.record(action="LOGIN_FAILED", actor_type="STAFF", ip_hash=ip_hash)
            raise InvalidCredentials("Correo o contraseña incorrectos")
        locked = user.locked_until is not None and user.locked_until > now
        if not user.active or locked or not password_ok:
            if not locked and user.active:
                failures = user.failed_logins + 1
                until = self.lockout.locked_until_after_failure(failures, now)
                self.users.record_login_failure(user.id, failures, until)
            self.audit.record(
                action="LOGIN_FAILED",
                actor_type="STAFF",
                actor_id=user.id,
                ip_hash=ip_hash,
                after={
                    "reason": "locked"
                    if locked
                    else "inactive"
                    if not user.active
                    else "bad_password"
                },
            )
            raise InvalidCredentials("Correo o contraseña incorrectos")

        new_hash = (
            self.hasher.hash(password) if self.hasher.needs_rehash(user.password_hash) else None
        )
        self.users.record_login_success(user.id, now, new_hash)

        session_token, csrf_token, session_id = (
            secrets.token_urlsafe(32),
            secrets.token_urlsafe(32),
            new_id(),
        )
        self.sessions.add(
            session_id=session_id,
            user_id=user.id,
            token_hash=token_hash(session_token),
            csrf_token_hash=token_hash(csrf_token),
            now=now,
            expires_at=now + self.session_policy.absolute,
            ip_hash=ip_hash,
            user_agent=user_agent,
        )
        self.audit.record(
            action="LOGIN_SUCCEEDED",
            actor_type="STAFF",
            actor_id=user.id,
            resource_type="session",
            resource_id=session_id,
            ip_hash=ip_hash,
        )
        principal = Principal(user.id, user.email, self.users.active_assignments(user.id))
        return LoginResult(session_token, csrf_token, AuthenticatedSession(session_id, principal))


@dataclass
class Authenticate:
    """Valida la cookie de sesión y, en métodos que modifican datos, el token CSRF."""

    sessions: SessionRepository
    users: StaffUserRepository
    clock: Clock
    session_policy: SessionPolicy = SessionPolicy()

    def execute(
        self, session_token: str | None, csrf_token: str | None, mutating: bool
    ) -> AuthenticatedSession:
        if not session_token:
            raise NotAuthenticated("Inicia sesión para continuar")
        now = self.clock.now()
        record = self.sessions.by_token_hash(token_hash(session_token))
        if (
            record is None
            or not record.user_active
            or not self.session_policy.is_active(
                expires_at=record.expires_at,
                last_seen_at=record.last_seen_at,
                revoked=record.revoked,
                now=now,
            )
        ):
            raise NotAuthenticated("Tu sesión terminó. Inicia sesión de nuevo")
        if mutating and not (
            csrf_token and hmac.compare_digest(token_hash(csrf_token), record.csrf_token_hash)
        ):
            raise CsrfCheckFailed("Falta o no es válido el token CSRF")
        self.sessions.touch(record.id, now)
        principal = Principal(
            record.user_id, record.email, self.users.active_assignments(record.user_id)
        )
        return AuthenticatedSession(record.id, principal)


@dataclass
class Logout:
    sessions: SessionRepository
    audit: AuditLog
    clock: Clock

    def execute(self, session: AuthenticatedSession) -> None:
        self.sessions.revoke(session.session_id, self.clock.now())
        self.audit.record(
            action="LOGOUT",
            actor_type="STAFF",
            actor_id=session.principal.user_id,
            resource_type="session",
            resource_id=session.session_id,
        )
