import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from ecovision.modules.identity.application.ports import (
    PasswordHasher,
    SecretCipher,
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
    PasswordChangeRequired,
    Principal,
    RoleAssignment,
    SessionPolicy,
    validate_new_password,
)
from ecovision.modules.identity.domain.totp import (
    InvalidMfaCode,
    MfaEnrollmentError,
    MfaEnrollmentRequired,
    MfaRequired,
    manual_key,
    matching_step,
    mfa_required,
    new_secret,
    provisioning_uri,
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
    mfa_enabled: bool = False
    password_change_required: bool = False  # contraseña temporal: solo puede cambiarla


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
        require_change: bool = False,
    ) -> UUID:
        parsed = Email(email)
        validate_new_password(password, parsed)
        if self.users.by_email(parsed) is not None:
            raise EmailAlreadyRegistered("Ya existe un usuario con ese correo")
        now, user_id = self.clock.now(), new_id()
        self.users.add(
            user_id, parsed, self.hasher.hash(password), display_name, now, require_change
        )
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
    cipher: SecretCipher | None = None
    lockout: LockoutPolicy = LockoutPolicy()
    session_policy: SessionPolicy = SessionPolicy()

    def execute(
        self,
        email: str,
        password: str,
        ip_hash: bytes | None,
        user_agent: str | None,
        totp_code: str | None = None,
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

        if user.mfa_secret_enc is not None:
            self._check_totp(
                user.id,
                user.mfa_secret_enc,
                user.mfa_last_step,
                user.failed_logins,
                totp_code,
                now,
                ip_hash,
            )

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
            # Solo se llega aquí con TOTP si _check_totp aceptó el código de esta petición.
            mfa_verified=user.mfa_secret_enc is not None,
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
        session = AuthenticatedSession(
            session_id, principal, user.mfa_secret_enc is not None, user.password_change_required
        )
        return LoginResult(session_token, csrf_token, session)

    def _check_totp(
        self,
        user_id: UUID,
        encrypted: bytes,
        last_step: int | None,
        failed_logins: int,
        code: str | None,
        now: datetime,
        ip_hash: bytes | None,
    ) -> None:
        """La contraseña ya fue correcta. Sin código se pide (no cuenta como fallo); un código
        incorrecto o repetido cuenta para el bloqueo, como una contraseña errónea."""
        if not code:
            raise MfaRequired("Escribe el código de 6 dígitos de tu app de autenticación")
        assert self.cipher is not None, "Login necesita el cifrador para cuentas con TOTP"
        secret = self.cipher.decrypt(encrypted, user_id.bytes)
        step = matching_step(secret, code, now.timestamp(), last_step)
        if step is None:
            failures = failed_logins + 1
            self.users.record_login_failure(
                user_id, failures, self.lockout.locked_until_after_failure(failures, now)
            )
            self.audit.record(
                action="LOGIN_FAILED",
                actor_type="STAFF",
                actor_id=user_id,
                ip_hash=ip_hash,
                after={"reason": "bad_totp"},
            )
            raise InvalidMfaCode("El código no es válido o ya se usó. Espera al siguiente")
        self.users.record_mfa_step(user_id, step)


@dataclass
class Authenticate:
    """Valida la cookie de sesión y, en métodos que modifican datos, el token CSRF. Sin la
    configuración de la cuenta completa (contraseña temporal sin cambiar, ADMIN sin TOTP), la
    sesión solo pasa donde `allow_account_setup`: /me, salir, cambiar la contraseña y alta TOTP."""

    sessions: SessionRepository
    users: StaffUserRepository
    clock: Clock
    session_policy: SessionPolicy = SessionPolicy()

    def execute(
        self,
        session_token: str | None,
        csrf_token: str | None,
        mutating: bool,
        allow_account_setup: bool = False,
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
        if not allow_account_setup:
            if record.password_change_required:
                raise PasswordChangeRequired("Cambia la contraseña temporal antes de continuar")
            if not record.mfa_verified and mfa_required(principal.assignments):
                raise MfaEnrollmentRequired("Configura el segundo factor (TOTP) antes de continuar")
        return AuthenticatedSession(
            record.id, principal, record.mfa_verified, record.password_change_required
        )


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


@dataclass(frozen=True, slots=True)
class MfaSetup:
    manual_key: str
    uri: str


@dataclass
class StartMfaEnrollment:
    """Genera un secreto pendiente; no se activa hasta confirmarlo con un código válido."""

    users: StaffUserRepository
    cipher: SecretCipher

    def execute(self, session: AuthenticatedSession) -> MfaSetup:
        user_id = session.principal.user_id
        enabled, _, _ = self.users.mfa_state(user_id)
        if enabled is not None:
            raise MfaEnrollmentError("El segundo factor ya está activo en esta cuenta")
        secret = new_secret()
        self.users.set_mfa_pending(user_id, self.cipher.encrypt(secret, user_id.bytes))
        return MfaSetup(manual_key(secret), provisioning_uri(secret, session.principal.email))


@dataclass
class ConfirmMfaEnrollment:
    users: StaffUserRepository
    sessions: SessionRepository
    cipher: SecretCipher
    audit: AuditLog
    clock: Clock

    def execute(self, session: AuthenticatedSession, code: str) -> None:
        user_id = session.principal.user_id
        enabled, pending, _ = self.users.mfa_state(user_id)
        if enabled is not None or pending is None:
            raise MfaEnrollmentError("Empieza de nuevo la configuración del segundo factor")
        step = matching_step(
            self.cipher.decrypt(pending, user_id.bytes), code, self.clock.now().timestamp(), None
        )
        if step is None:
            raise MfaEnrollmentError("El código no coincide. Revisa la hora del teléfono")
        self.users.enable_mfa(user_id, pending, step)
        # Solo esta sesión queda verificada; las abiertas antes sin código se cierran.
        self.sessions.mark_mfa_verified(session.session_id)
        self.sessions.revoke_all_except(user_id, session.session_id, self.clock.now())
        self.audit.record(
            action="MFA_ENABLED",
            actor_type="STAFF",
            actor_id=user_id,
            resource_type="user",
            resource_id=user_id,
        )


@dataclass
class ResetMfa:
    """Recuperación por CLI (quien opera el servidor): la persona vuelve a configurarlo."""

    users: StaffUserRepository
    sessions: SessionRepository
    audit: AuditLog
    clock: Clock

    def execute(self, email: str) -> None:
        user_id = self.users.reset_mfa(Email(email))
        if user_id is None:
            raise InvalidEmail("No existe un usuario con ese correo")
        self.sessions.revoke_all_except(user_id, None, self.clock.now())  # todas, por si acaso
        self.audit.record(
            action="MFA_RESET", actor_type="SYSTEM", resource_type="user", resource_id=user_id
        )
