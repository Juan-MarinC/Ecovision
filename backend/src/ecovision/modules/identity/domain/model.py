"""Identidad del personal y autorización con alcance territorial (DOMAIN_MODEL §2.7, ADR-0008)."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID

from ecovision.modules.identity.domain.common_passwords import is_common_password
from ecovision.shared.kernel import DomainError

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 12
# Tope para que nadie envíe megabytes a Argon2 (coste de CPU y memoria).
MAX_PASSWORD_LENGTH = 128


class InvalidEmail(DomainError):
    code = "INVALID_EMAIL"


class WeakPassword(DomainError):
    code = "WEAK_PASSWORD"


class InvalidCredentials(DomainError):
    """Mensaje único para email inexistente, contraseña errónea, cuenta bloqueada o desactivada
    (evita revelar qué cuentas existen)."""

    code = "INVALID_CREDENTIALS"


class NotAuthenticated(DomainError):
    code = "NOT_AUTHENTICATED"


class CsrfCheckFailed(DomainError):
    code = "CSRF_FAILED"


class Forbidden(DomainError):
    code = "FORBIDDEN"


class InvalidRoleAssignment(DomainError):
    code = "INVALID_ROLE_ASSIGNMENT"


class EmailAlreadyRegistered(DomainError):
    code = "EMAIL_ALREADY_REGISTERED"


class PasswordChangeRequired(DomainError):
    """La sesión se abrió con una contraseña temporal: solo sirve para cambiarla."""

    code = "PASSWORD_CHANGE_REQUIRED"


class InvalidCurrentPassword(DomainError):
    code = "INVALID_CURRENT_PASSWORD"


class StaffChangeNotAllowed(DomainError):
    """Cambios del personal que dejarían el panel sin control (p. ej., sin ningún ADMIN)."""

    code = "STAFF_CHANGE_NOT_ALLOWED"


class StaffMemberNotFound(DomainError):
    code = "NOT_FOUND"


@dataclass(frozen=True, slots=True)
class Email:
    value: str

    def __post_init__(self) -> None:
        normalized = self.value.strip().lower()
        if len(normalized) > 254 or not _EMAIL_RE.match(normalized):
            raise InvalidEmail("El correo electrónico no es válido")
        object.__setattr__(self, "value", normalized)


def validate_new_password(password: str, email: Email) -> None:
    """Largo, sin el usuario del correo y fuera de la lista de comunes (common_passwords)."""
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        raise WeakPassword(
            f"La contraseña debe tener entre {MIN_PASSWORD_LENGTH} y {MAX_PASSWORD_LENGTH}"
            " caracteres"
        )
    if email.value.split("@")[0] in password.lower():
        raise WeakPassword("La contraseña no puede contener el usuario del correo")
    if is_common_password(password):
        raise WeakPassword(
            "Esa contraseña es muy común o fácil de adivinar."
            " Prueba con una frase de varias palabras"
        )


class Role(StrEnum):
    ADMIN = "ADMIN"
    MODERATOR = "MODERATOR"
    ORG_OPERATOR = "ORG_OPERATOR"
    ANALYST = "ANALYST"


class Permission(StrEnum):
    REPORT_READ = "report:read"
    REPORT_MODERATE = "report:moderate"
    MEDIA_MODERATE = "media:moderate"
    CP_READ = "cp:read"
    CP_MANAGE = "cp:manage"
    CP_VERIFY = "cp:verify"
    INTERVENTION_READ = "intervention:read"
    INTERVENTION_MANAGE = "intervention:manage"
    ANALYTICS_READ = "analytics:read"
    USER_MANAGE = "user:manage"
    ORG_MANAGE = "org:manage"
    TERRITORY_MANAGE = "territory:manage"
    AUDIT_READ = "audit:read"


P = Permission
ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.ADMIN: frozenset(Permission),
    Role.MODERATOR: frozenset(
        {
            P.REPORT_READ,
            P.REPORT_MODERATE,
            P.MEDIA_MODERATE,
            P.CP_READ,
            P.CP_MANAGE,
            P.CP_VERIFY,
            P.INTERVENTION_READ,
            P.INTERVENTION_MANAGE,
            P.ANALYTICS_READ,
        }
    ),
    Role.ORG_OPERATOR: frozenset({P.CP_READ, P.INTERVENTION_READ, P.INTERVENTION_MANAGE}),
    Role.ANALYST: frozenset({P.REPORT_READ, P.CP_READ, P.INTERVENTION_READ, P.ANALYTICS_READ}),
}


@dataclass(frozen=True, slots=True)
class RoleAssignment:
    role: Role
    territory_id: UUID | None = None
    organization_id: UUID | None = None

    def __post_init__(self) -> None:
        if self.role is Role.ADMIN and (self.territory_id or self.organization_id):
            raise InvalidRoleAssignment("El rol ADMIN es global: sin territorio ni organización")
        if self.role is Role.MODERATOR and self.territory_id is None:
            raise InvalidRoleAssignment("Un moderador necesita un territorio")
        if self.role is Role.ORG_OPERATOR and self.organization_id is None:
            raise InvalidRoleAssignment("Un operador necesita una organización")


@dataclass(frozen=True, slots=True)
class Principal:
    """Usuario autenticado del personal con sus asignaciones vigentes."""

    user_id: UUID
    email: str
    assignments: tuple[RoleAssignment, ...]

    def can(
        self,
        permission: Permission,
        territory_path: Sequence[UUID] = (),
        organization_id: UUID | None = None,
    ) -> bool:
        """`territory_path` = ids del territorio del recurso y de todos sus ancestros: un
        alcance sobre la comuna cubre todos sus barrios."""
        for a in self.assignments:
            if permission not in ROLE_PERMISSIONS[a.role]:
                continue
            if a.organization_id is not None and a.organization_id != organization_id:
                continue
            if a.territory_id is None or a.territory_id in territory_path:
                return True
        return False

    def require(
        self,
        permission: Permission,
        territory_path: Sequence[UUID] = (),
        organization_id: UUID | None = None,
    ) -> None:
        if not self.can(permission, territory_path, organization_id):
            raise Forbidden("No tienes permiso para esta acción en este territorio")


@dataclass(frozen=True, slots=True)
class LockoutPolicy:
    """[H] Bloqueo progresivo ante intentos fallidos de inicio de sesión."""

    max_failures: int = 5
    lock_for: timedelta = timedelta(minutes=15)

    def locked_until_after_failure(self, failures: int, now: datetime) -> datetime | None:
        return now + self.lock_for if failures >= self.max_failures else None


@dataclass(frozen=True, slots=True)
class SessionPolicy:
    """[H] Duración absoluta y expiración por inactividad de las sesiones del personal."""

    absolute: timedelta = timedelta(hours=8)
    idle: timedelta = timedelta(minutes=30)

    def is_active(
        self, *, expires_at: datetime, last_seen_at: datetime, revoked: bool, now: datetime
    ) -> bool:
        return not revoked and now < expires_at and now - last_seen_at < self.idle
