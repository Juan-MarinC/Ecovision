"""Gestión del personal desde el panel (API_DESIGN §3.6, ADR-0008). Solo ADMIN (`user:manage`).

Salvaguardas: nadie se desactiva ni se quita su propio rol ADMIN, y siempre queda al menos un ADMIN
activo. Las contraseñas temporales las genera el servidor, se muestran una sola vez y hay que
cambiarlas al entrar; nunca se guardan en claro ni van a la auditoría."""

import secrets
from dataclasses import dataclass
from uuid import UUID

from ecovision.modules.identity.application.ports import (
    PasswordHasher,
    SessionRepository,
    StaffMember,
    StaffUserRecord,
    StaffUserRepository,
)
from ecovision.modules.identity.application.use_cases import AuthenticatedSession, CreateStaffUser
from ecovision.modules.identity.domain.model import (
    Email,
    InvalidCurrentPassword,
    LockoutPolicy,
    Permission,
    Principal,
    Role,
    RoleAssignment,
    StaffChangeNotAllowed,
    StaffMemberNotFound,
    WeakPassword,
    validate_new_password,
)
from ecovision.shared.audit import AuditLog
from ecovision.shared.kernel import Clock

# Sin caracteres que se confundan al dictarla o copiarla a mano (0/O, 1/I/L).
_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def temporary_password() -> str:
    """16 caracteres aleatorios (~79 bits) en grupos de 4: «K7QM-2HXP-9RTA-WC4D»."""
    chars = "".join(secrets.choice(_ALPHABET) for _ in range(16))
    return "-".join(chars[i : i + 4] for i in range(0, 16, 4))


@dataclass(frozen=True, slots=True)
class NewStaffMember:
    user_id: UUID
    temporary_password: str


@dataclass
class ManageStaff:
    users: StaffUserRepository
    sessions: SessionRepository
    hasher: PasswordHasher
    audit: AuditLog
    clock: Clock

    def members(self, actor: Principal) -> list[StaffMember]:
        actor.require(Permission.USER_MANAGE)
        return self.users.list_staff()

    def create(
        self, actor: Principal, email: str, display_name: str | None, assignment: RoleAssignment
    ) -> NewStaffMember:
        actor.require(Permission.USER_MANAGE)
        password = temporary_password()
        user_id = CreateStaffUser(self.users, self.hasher, self.audit, self.clock).execute(
            email, password, display_name, assignment, actor.user_id, require_change=True
        )
        return NewStaffMember(user_id, password)

    def set_active(self, actor: Principal, user_id: UUID, active: bool) -> None:
        actor.require(Permission.USER_MANAGE)
        user = self._user(user_id)
        if user.active == active:
            return
        if not active:
            if user_id == actor.user_id:
                raise StaffChangeNotAllowed("No puedes desactivar tu propia cuenta")
            self._keep_an_admin(user_id)
        now = self.clock.now()
        self.users.set_active(user_id, active)
        if not active:  # pierde el acceso en el acto, no al expirar la sesión
            self.sessions.revoke_all_except(user_id, None, now)
        self._record("USER_ENABLED" if active else "USER_DISABLED", actor, user_id)

    def grant(self, actor: Principal, user_id: UUID, assignment: RoleAssignment) -> UUID:
        actor.require(Permission.USER_MANAGE)
        self._user(user_id)
        if assignment in self.users.active_assignments(user_id):
            raise StaffChangeNotAllowed("Esta persona ya tiene ese rol")
        assignment_id = self.users.add_assignment(
            user_id, assignment, actor.user_id, self.clock.now()
        )
        self._record("ROLE_GRANTED", actor, user_id, _describe(assignment))
        return assignment_id

    def revoke(self, actor: Principal, user_id: UUID, assignment_id: UUID) -> None:
        actor.require(Permission.USER_MANAGE)
        assignment = self.users.active_assignment(user_id, assignment_id)
        if assignment is None:
            raise StaffMemberNotFound("Ese rol no existe o ya se quitó")
        if assignment.role is Role.ADMIN:
            if user_id == actor.user_id:
                raise StaffChangeNotAllowed("No puedes quitarte tu propio rol de administrador")
            admin_roles = [
                a for a in self.users.active_assignments(user_id) if a.role is Role.ADMIN
            ]
            if len(admin_roles) == 1:
                self._keep_an_admin(user_id)
        self.users.revoke_assignment(assignment_id, self.clock.now())
        self._record("ROLE_REVOKED", actor, user_id, _describe(assignment))

    def reset_password(self, actor: Principal, user_id: UUID) -> str:
        """Para quien olvidó la suya: genera otra temporal y cierra sus sesiones."""
        actor.require(Permission.USER_MANAGE)
        if user_id == actor.user_id:
            raise StaffChangeNotAllowed("Para tu propia cuenta usa «Cambiar contraseña»")
        self._user(user_id, for_update=True)
        password = temporary_password()
        self.users.set_password(user_id, self.hasher.hash(password), change_required=True)
        self.sessions.revoke_all_except(user_id, None, self.clock.now())
        self._record("PASSWORD_RESET", actor, user_id)
        return password

    def _user(self, user_id: UUID, *, for_update: bool = False) -> StaffUserRecord:
        user = self.users.by_id(user_id, for_update=for_update)
        if user is None:
            raise StaffMemberNotFound("No existe esa persona del personal")
        return user

    def _keep_an_admin(self, leaving: UUID) -> None:
        if self.users.active_admin_ids() - {leaving} == set():
            raise StaffChangeNotAllowed("Debe quedar al menos un administrador activo")

    def _record(
        self, action: str, actor: Principal, user_id: UUID, after: dict[str, str] | None = None
    ) -> None:
        self.audit.record(
            action=action,
            actor_type="STAFF",
            actor_id=actor.user_id,
            resource_type="user",
            resource_id=user_id,
            after=after,
        )


def _describe(a: RoleAssignment) -> dict[str, str]:
    out = {"role": a.role.value}
    if a.territory_id:
        out["territory_id"] = str(a.territory_id)
    if a.organization_id:
        out["organization_id"] = str(a.organization_id)
    return out


@dataclass
class ChangeOwnPassword:
    """Cualquiera del personal. Una contraseña actual errónea cuenta para el bloqueo, como en el
    login: una sesión robada no sirve para adivinarla. Cambiarla cierra las demás sesiones."""

    users: StaffUserRepository
    sessions: SessionRepository
    hasher: PasswordHasher
    audit: AuditLog
    clock: Clock
    lockout: LockoutPolicy = LockoutPolicy()

    def execute(self, session: AuthenticatedSession, current: str, new: str) -> None:
        user_id, now = session.principal.user_id, self.clock.now()
        user = self.users.by_id(user_id, for_update=True)
        if user is None:
            raise StaffMemberNotFound("No existe esa persona del personal")
        if not self.hasher.verify(user.password_hash, current):
            failures = user.failed_logins + 1
            until = self.lockout.locked_until_after_failure(failures, now)
            self.users.record_login_failure(user_id, failures, until)
            if until is not None:  # bloqueada: también se cierran sus sesiones
                self.sessions.revoke_all_except(user_id, None, now)
            self.audit.record(
                action="PASSWORD_CHANGE_FAILED",
                actor_type="STAFF",
                actor_id=user_id,
                resource_type="user",
                resource_id=user_id,
            )
            raise InvalidCurrentPassword("La contraseña actual no es correcta")
        if new == current:
            raise WeakPassword("La contraseña nueva debe ser distinta de la actual")
        validate_new_password(new, Email(user.email))
        self.users.set_password(user_id, self.hasher.hash(new), change_required=False)
        self.sessions.revoke_all_except(user_id, session.session_id, now)
        self.audit.record(
            action="PASSWORD_CHANGED",
            actor_type="STAFF",
            actor_id=user_id,
            resource_type="user",
            resource_id=user_id,
        )
