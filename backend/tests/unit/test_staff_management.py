"""Gestión del personal (ADR-0008, API_DESIGN §3.6) con dobles en memoria: contraseñas comunes,
contraseñas temporales y salvaguardas para no dejar el panel sin control."""

from dataclasses import replace
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import pytest

from ecovision.modules.identity.application.ports import StaffUserRecord
from ecovision.modules.identity.application.staff import (
    ChangeOwnPassword,
    ManageStaff,
    temporary_password,
)
from ecovision.modules.identity.application.use_cases import AuthenticatedSession
from ecovision.modules.identity.domain.common_passwords import is_common_password
from ecovision.modules.identity.domain.model import (
    Email,
    Forbidden,
    InvalidCurrentPassword,
    Principal,
    Role,
    RoleAssignment,
    StaffChangeNotAllowed,
    StaffMemberNotFound,
    WeakPassword,
    validate_new_password,
)

GOOD = "cielo verde sobre Castilla"  # noqa: S105 - credencial sintética de test
TEMP = "K7QM-2HXP-9RTA-WC4D"  # noqa: S105 - temporal sintética de test


@pytest.mark.parametrize(
    "password",
    [
        "Medellin2026!",
        "Colombia123456",
        "contraseña2026",
        "Contrasena-1234",
        "123456789012",
        "abcdefghijkl",
        "aaaaaaaaaaaa",
        "abababababab",
        "qwertyuiop12",
        "EcovisionMedellin",
        "adminadminadmin",
        "Password1234!",
        "Te amo 1234567",
    ],
)
def test_common_or_guessable_passwords_are_rejected(password: str) -> None:
    assert is_common_password(password)
    with pytest.raises(WeakPassword):
        validate_new_password(password, Email("ana@example.org"))


@pytest.mark.parametrize(
    "password",
    [GOOD, "tres gatos bailan en la loma", "Juan Perez 2020 calle 44", "839204758163"],
)
def test_long_unusual_passwords_are_accepted(password: str) -> None:
    assert not is_common_password(password)


def test_temporary_passwords_are_random_unambiguous_and_valid() -> None:
    samples = {temporary_password() for _ in range(200)}
    assert len(samples) == 200
    for p in samples:
        assert len(p) == 19 and p.count("-") == 3 and not set(p) & set("01IOL")
        validate_new_password(p, Email("ana@example.org"))


class Clock:
    def now(self) -> datetime:
        return datetime(2026, 12, 1, 12, tzinfo=UTC)


class Hasher:
    def hash(self, password: str) -> str:
        return f"h:{password}"

    def verify(self, password_hash: str | None, password: str) -> bool:
        return password_hash == f"h:{password}"

    def needs_rehash(self, password_hash: str) -> bool:
        return False


class Audit:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    @property
    def actions(self) -> list[str]:
        return [e["action"] for e in self.entries]

    def record(self, **kw: Any) -> None:
        self.entries.append(kw)


class Users:
    def __init__(self) -> None:
        self.records: dict[UUID, StaffUserRecord] = {}
        self.roles: dict[UUID, tuple[UUID, RoleAssignment]] = {}  # id -> (usuario, rol)
        self.revoked: set[UUID] = set()

    def person(self, role: RoleAssignment, password: str = GOOD) -> UUID:
        uid = uuid4()
        self.records[uid] = StaffUserRecord(
            uid, f"{uid}@example.org", f"h:{password}", True, 0, None
        )
        self.roles[uuid4()] = (uid, role)
        return uid

    def by_email(self, email: Email, *, for_update: bool = False) -> StaffUserRecord | None:
        return next((u for u in self.records.values() if u.email == email.value), None)

    def by_id(self, user_id: UUID, *, for_update: bool = False) -> StaffUserRecord | None:
        return self.records.get(user_id)

    def add(self, user_id: UUID, email: Email, pw: str, name: Any, now: Any, change: bool) -> None:
        self.records[user_id] = StaffUserRecord(
            user_id, email.value, pw, True, 0, None, password_change_required=change
        )

    def add_assignment(self, user_id: UUID, a: RoleAssignment, by: Any, now: Any) -> UUID:
        rid = uuid4()
        self.roles[rid] = (user_id, a)
        return rid

    def active_assignments(self, user_id: UUID) -> tuple[RoleAssignment, ...]:
        return tuple(
            a for rid, (u, a) in self.roles.items() if u == user_id and rid not in self.revoked
        )

    def active_assignment(self, user_id: UUID, rid: UUID) -> RoleAssignment | None:
        owner, a = self.roles.get(rid, (None, None))
        return a if owner == user_id and rid not in self.revoked else None

    def revoke_assignment(self, rid: UUID, now: Any) -> None:
        self.revoked.add(rid)

    def active_admin_ids(self) -> set[UUID]:
        return {
            u
            for rid, (u, a) in self.roles.items()
            if a.role is Role.ADMIN and rid not in self.revoked and self.records[u].active
        }

    def set_active(self, user_id: UUID, active: bool) -> None:
        self.records[user_id] = replace(self.records[user_id], active=active)

    def set_password(self, user_id: UUID, password_hash: str, change_required: bool) -> None:
        self.records[user_id] = replace(
            self.records[user_id],
            password_hash=password_hash,
            password_change_required=change_required,
            failed_logins=0,
            locked_until=None,
        )

    def record_login_failure(self, user_id: UUID, failures: int, until: Any) -> None:
        self.records[user_id] = replace(
            self.records[user_id], failed_logins=failures, locked_until=until
        )

    def list_staff(self) -> list[Any]:
        return list(self.records.values())


class Sessions:
    def __init__(self) -> None:
        self.revoked: list[tuple[UUID, UUID | None]] = []

    def revoke_all_except(self, user_id: UUID, keep: UUID | None, now: Any) -> None:
        self.revoked.append((user_id, keep))


@pytest.fixture
def world() -> tuple[Users, Sessions, Audit, ManageStaff, Principal]:
    users, sessions, audit = Users(), Sessions(), Audit()
    manage = ManageStaff(users, sessions, Hasher(), audit, Clock())  # type: ignore[arg-type]
    admin_id = users.person(RoleAssignment(Role.ADMIN))
    admin = Principal(admin_id, users.records[admin_id].email, users.active_assignments(admin_id))
    return users, sessions, audit, manage, admin


def test_only_admins_manage_staff(world: Any) -> None:
    users, _, _, manage, _ = world
    mod_id = users.person(RoleAssignment(Role.MODERATOR, territory_id=uuid4()))
    moderator = Principal(mod_id, "m@example.org", users.active_assignments(mod_id))
    with pytest.raises(Forbidden):
        manage.members(moderator)
    with pytest.raises(Forbidden):
        manage.create(moderator, "x@example.org", None, RoleAssignment(Role.ANALYST))


def test_new_staff_get_a_temporary_password_they_must_change(world: Any) -> None:
    users, _, audit, manage, admin = world
    scope = RoleAssignment(Role.MODERATOR, territory_id=uuid4())
    new = manage.create(admin, "nueva@example.org", "Nueva", scope)
    record = users.records[new.user_id]
    assert record.password_change_required and record.password_hash == f"h:{new.temporary_password}"
    assert users.active_assignments(new.user_id) == (scope,)
    assert audit.actions == ["USER_CREATED"]
    assert new.temporary_password not in repr(audit.entries)  # nunca va a la auditoría


def test_nobody_locks_themselves_out(world: Any) -> None:
    users, _, _, manage, admin = world
    own_admin_role = next(rid for rid, (u, _) in users.roles.items() if u == admin.user_id)
    with pytest.raises(StaffChangeNotAllowed):
        manage.set_active(admin, admin.user_id, False)
    with pytest.raises(StaffChangeNotAllowed):
        manage.revoke(admin, admin.user_id, own_admin_role)
    with pytest.raises(StaffChangeNotAllowed):
        manage.reset_password(admin, admin.user_id)


def test_the_last_active_admin_cannot_be_removed(world: Any) -> None:
    users, _, _, manage, admin = world
    other = users.person(RoleAssignment(Role.ADMIN))
    users.set_active(admin.user_id, False)  # p. ej., otra persona lo desactivó a la vez
    other_role = next(rid for rid, (u, _) in users.roles.items() if u == other)
    with pytest.raises(StaffChangeNotAllowed):
        manage.revoke(admin, other, other_role)
    with pytest.raises(StaffChangeNotAllowed):
        manage.set_active(admin, other, False)


def test_disabling_closes_sessions_and_roles_can_be_granted_and_revoked(world: Any) -> None:
    users, sessions, audit, manage, admin = world
    person = users.person(RoleAssignment(Role.MODERATOR, territory_id=uuid4()))
    manage.set_active(admin, person, False)
    assert not users.records[person].active and sessions.revoked == [(person, None)]
    manage.set_active(admin, person, True)

    analyst = RoleAssignment(Role.ANALYST)
    rid = manage.grant(admin, person, analyst)
    with pytest.raises(StaffChangeNotAllowed):  # ya lo tiene
        manage.grant(admin, person, analyst)
    manage.revoke(admin, person, rid)
    assert analyst not in users.active_assignments(person)
    with pytest.raises(StaffMemberNotFound):  # ya se quitó
        manage.revoke(admin, person, rid)
    assert audit.actions == ["USER_DISABLED", "USER_ENABLED", "ROLE_GRANTED", "ROLE_REVOKED"]


def test_password_reset_unlocks_and_forces_a_change(world: Any) -> None:
    users, sessions, audit, manage, admin = world
    person = users.person(RoleAssignment(Role.ANALYST))
    users.record_login_failure(person, 5, Clock().now())
    temp = manage.reset_password(admin, person)
    record = users.records[person]
    assert record.password_hash == f"h:{temp}" and record.password_change_required
    assert record.failed_logins == 0 and record.locked_until is None
    assert sessions.revoked == [(person, None)] and audit.actions == ["PASSWORD_RESET"]
    assert temp not in repr(audit.entries)


def test_changing_your_own_password(world: Any) -> None:
    users, sessions, audit, _, _ = world
    person = users.person(RoleAssignment(Role.ANALYST), TEMP)
    users.records[person] = replace(users.records[person], password_change_required=True)
    session = AuthenticatedSession(uuid4(), Principal(person, users.records[person].email, ()))
    change = ChangeOwnPassword(users, sessions, Hasher(), audit, Clock())  # type: ignore[arg-type]

    with pytest.raises(WeakPassword):
        change.execute(session, TEMP, "Medellin2026!!")
    with pytest.raises(WeakPassword):
        change.execute(session, TEMP, TEMP)
    change.execute(session, TEMP, GOOD)
    record = users.records[person]
    assert record.password_hash == f"h:{GOOD}" and not record.password_change_required
    assert sessions.revoked == [(person, session.session_id)]  # las demás se cierran
    assert audit.actions == ["PASSWORD_CHANGED"]


def test_guessing_the_current_password_locks_the_account(world: Any) -> None:
    users, sessions, audit, _, _ = world
    person = users.person(RoleAssignment(Role.ANALYST))
    session = AuthenticatedSession(uuid4(), Principal(person, users.records[person].email, ()))
    change = ChangeOwnPassword(users, sessions, Hasher(), audit, Clock())  # type: ignore[arg-type]
    for _ in range(5):
        with pytest.raises(InvalidCurrentPassword):
            change.execute(session, "no es la mía", "tres gatos bailan en la loma")
    assert users.records[person].locked_until is not None
    assert sessions.revoked == [(person, None)]  # bloqueada: también pierde la sesión
    assert audit.actions == ["PASSWORD_CHANGE_FAILED"] * 5
