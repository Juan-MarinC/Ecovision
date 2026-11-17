from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from ecovision.modules.identity.domain.model import (
    Email,
    Forbidden,
    InvalidEmail,
    InvalidRoleAssignment,
    LockoutPolicy,
    Permission,
    Principal,
    Role,
    RoleAssignment,
    SessionPolicy,
    WeakPassword,
    validate_new_password,
)

NOW = datetime(2026, 11, 17, 12, tzinfo=UTC)
MEDELLIN, CASTILLA, TEJELO, ROBLEDO = uuid4(), uuid4(), uuid4(), uuid4()
TEJELO_PATH = (TEJELO, CASTILLA, MEDELLIN)


def test_email_is_normalized_and_validated() -> None:
    assert Email("  Ana@Example.ORG ").value == "ana@example.org"
    for bad in ["", "sin-arroba", "a@b", "a b@c.co", "x" * 250 + "@a.co"]:
        with pytest.raises(InvalidEmail):
            Email(bad)


@pytest.mark.parametrize(
    "password",
    ["corta123", "x" * 129, "ana.lopez-segura-2026"],  # la última contiene el usuario
)
def test_weak_passwords_are_rejected(password: str) -> None:
    with pytest.raises(WeakPassword):
        validate_new_password(password, Email("ana.lopez@example.org"))


def test_reasonable_password_is_accepted() -> None:
    validate_new_password("cielo verde sobre Castilla", Email("ana@example.org"))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"role": Role.ADMIN, "territory_id": uuid4()},
        {"role": Role.MODERATOR},
        {"role": Role.ORG_OPERATOR},
    ],
)
def test_role_assignment_invariants(kwargs: dict[str, object]) -> None:
    with pytest.raises(InvalidRoleAssignment):
        RoleAssignment(**kwargs)  # type: ignore[arg-type]


def principal(*assignments: RoleAssignment) -> Principal:
    return Principal(uuid4(), "x@example.org", assignments)


def test_moderator_scope_on_a_commune_covers_its_neighborhoods_only() -> None:
    moderator = principal(RoleAssignment(Role.MODERATOR, territory_id=CASTILLA))
    assert moderator.can(Permission.REPORT_MODERATE, TEJELO_PATH)
    assert not moderator.can(Permission.REPORT_MODERATE, (ROBLEDO, MEDELLIN))
    assert not moderator.can(Permission.REPORT_MODERATE)  # recurso sin territorio
    assert not moderator.can(Permission.USER_MANAGE, TEJELO_PATH)  # permiso fuera del rol
    with pytest.raises(Forbidden):
        moderator.require(Permission.REPORT_MODERATE, (ROBLEDO, MEDELLIN))


def test_admin_is_global_and_analyst_is_read_only() -> None:
    assert principal(RoleAssignment(Role.ADMIN)).can(Permission.AUDIT_READ)
    analyst = principal(RoleAssignment(Role.ANALYST))
    assert analyst.can(Permission.ANALYTICS_READ, TEJELO_PATH)
    assert not analyst.can(Permission.REPORT_MODERATE, TEJELO_PATH)


def test_org_operator_acts_only_for_its_organization() -> None:
    org = uuid4()
    operator = principal(RoleAssignment(Role.ORG_OPERATOR, organization_id=org))
    assert operator.can(Permission.INTERVENTION_MANAGE, TEJELO_PATH, organization_id=org)
    assert not operator.can(Permission.INTERVENTION_MANAGE, TEJELO_PATH, organization_id=uuid4())


def test_lockout_after_max_failures() -> None:
    policy = LockoutPolicy(max_failures=5, lock_for=timedelta(minutes=15))
    assert policy.locked_until_after_failure(4, NOW) is None
    assert policy.locked_until_after_failure(5, NOW) == NOW + timedelta(minutes=15)


def test_session_expires_by_idle_absolute_or_revocation() -> None:
    policy = SessionPolicy(absolute=timedelta(hours=8), idle=timedelta(minutes=30))
    ok = {"expires_at": NOW + timedelta(hours=1), "last_seen_at": NOW, "revoked": False}
    assert policy.is_active(**ok, now=NOW + timedelta(minutes=29))  # type: ignore[arg-type]
    assert not policy.is_active(**ok, now=NOW + timedelta(minutes=31))  # type: ignore[arg-type]
    assert not policy.is_active(**{**ok, "revoked": True}, now=NOW)  # type: ignore[arg-type]
    assert not policy.is_active(  # type: ignore[arg-type]
        **{**ok, "expires_at": NOW}, now=NOW
    )
