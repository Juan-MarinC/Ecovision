from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import pytest

from ecovision.modules.identity.application.ports import SessionRecord, StaffUserRecord
from ecovision.modules.identity.application.use_cases import (
    Authenticate,
    CreateStaffUser,
    Login,
    token_hash,
)
from ecovision.modules.identity.domain.model import (
    CsrfCheckFailed,
    Email,
    EmailAlreadyRegistered,
    InvalidCredentials,
    NotAuthenticated,
    Role,
    RoleAssignment,
)
from ecovision.modules.identity.domain.totp import MfaEnrollmentRequired

PASSWORD = "cielo verde sobre Castilla"  # noqa: S105 - credencial sintética de test


class Clock:
    def __init__(self) -> None:
        self.t = datetime(2026, 11, 17, 12, tzinfo=UTC)

    def now(self) -> datetime:
        return self.t


class FakeHasher:
    def __init__(self) -> None:
        self.verify_calls = 0

    def hash(self, password: str) -> str:
        return f"h:{password}"

    def verify(self, password_hash: str | None, password: str) -> bool:
        self.verify_calls += 1
        return password_hash == f"h:{password}"

    def needs_rehash(self, password_hash: str) -> bool:
        return False


class FakeAudit:
    def __init__(self) -> None:
        self.actions: list[str] = []

    def record(self, *, action: str, **_: Any) -> None:
        self.actions.append(action)


class FakeUsers:
    def __init__(self) -> None:
        self.by_id: dict[UUID, StaffUserRecord] = {}
        self.assignments: dict[UUID, list[RoleAssignment]] = {}

    def by_email(self, email: Email, *, for_update: bool = False) -> StaffUserRecord | None:
        return next((u for u in self.by_id.values() if u.email == email.value), None)

    def add(
        self,
        user_id: UUID,
        email: Email,
        password_hash: str,
        name: str | None,
        now: datetime,
        change_required: bool = False,
    ) -> None:
        self.by_id[user_id] = StaffUserRecord(
            user_id,
            email.value,
            password_hash,
            True,
            0,
            None,
            password_change_required=change_required,
        )

    def record_login_failure(
        self, user_id: UUID, failures: int, locked_until: datetime | None
    ) -> None:
        self.by_id[user_id] = replace(
            self.by_id[user_id], failed_logins=failures, locked_until=locked_until
        )

    def record_login_success(self, user_id: UUID, now: datetime, new_hash: str | None) -> None:
        self.by_id[user_id] = replace(self.by_id[user_id], failed_logins=0, locked_until=None)

    def active_assignments(self, user_id: UUID) -> tuple[RoleAssignment, ...]:
        return tuple(self.assignments.get(user_id, []))

    def add_assignment(
        self, user_id: UUID, assignment: RoleAssignment, granted_by: UUID | None, now: datetime
    ) -> None:
        self.assignments.setdefault(user_id, []).append(assignment)


class FakeSessions:
    def __init__(self, users: FakeUsers) -> None:
        self.users = users
        self.rows: dict[bytes, dict[str, Any]] = {}

    def add(self, **kw: Any) -> None:
        self.rows[kw["token_hash"]] = {**kw, "last_seen_at": kw["now"], "revoked": False}

    def by_token_hash(self, h: bytes) -> SessionRecord | None:
        r = self.rows.get(h)
        if r is None:
            return None
        user = self.users.by_id[r["user_id"]]
        return SessionRecord(
            r["session_id"],
            r["user_id"],
            user.email,
            user.active,
            r["csrf_token_hash"],
            r["last_seen_at"],
            r["expires_at"],
            r["revoked"],
        )

    def touch(self, session_id: UUID, now: datetime) -> None:
        for r in self.rows.values():
            if r["session_id"] == session_id:
                r["last_seen_at"] = now

    def revoke(self, session_id: UUID, now: datetime) -> None: ...


@pytest.fixture
def env() -> dict[str, Any]:
    users = FakeUsers()
    e: dict[str, Any] = {
        "users": users,
        "sessions": FakeSessions(users),
        "hasher": FakeHasher(),
        "audit": FakeAudit(),
        "clock": Clock(),
    }
    CreateStaffUser(users, e["hasher"], e["audit"], e["clock"]).execute(
        "ana@example.org", PASSWORD, "Ana", RoleAssignment(Role.ADMIN)
    )
    return e


def login(e: dict[str, Any]) -> Login:
    return Login(e["users"], e["sessions"], e["hasher"], e["audit"], e["clock"])


def authenticate(e: dict[str, Any]) -> Authenticate:
    return Authenticate(e["sessions"], e["users"], e["clock"])


def test_duplicate_email_is_rejected(env: dict[str, Any]) -> None:
    with pytest.raises(EmailAlreadyRegistered):
        CreateStaffUser(env["users"], env["hasher"], env["audit"], env["clock"]).execute(
            "ANA@example.org", PASSWORD, None, RoleAssignment(Role.ADMIN)
        )


def test_login_returns_tokens_and_stores_only_hashes(env: dict[str, Any]) -> None:
    result = login(env).execute("Ana@Example.org", PASSWORD, None, "tests")
    assert result.session.principal.assignments == (RoleAssignment(Role.ADMIN),)
    stored = next(iter(env["sessions"].rows.values()))
    assert stored["token_hash"] == token_hash(result.session_token) != result.session_token
    assert "LOGIN_SUCCEEDED" in env["audit"].actions


def test_unknown_email_still_verifies_a_hash(env: dict[str, Any]) -> None:
    with pytest.raises(InvalidCredentials):
        login(env).execute("nadie@example.org", PASSWORD, None, None)
    assert env["hasher"].verify_calls == 1  # mismo coste que con un usuario real


def test_account_locks_after_five_failures_even_with_correct_password(env: dict[str, Any]) -> None:
    for _ in range(5):
        with pytest.raises(InvalidCredentials):
            login(env).execute("ana@example.org", "contraseña equivocada", None, None)
    with pytest.raises(InvalidCredentials):
        login(env).execute("ana@example.org", PASSWORD, None, None)

    env["clock"].t += timedelta(minutes=16)  # pasa el bloqueo
    assert login(env).execute("ana@example.org", PASSWORD, None, None).session_token


def test_authenticate_requires_csrf_only_for_mutations(env: dict[str, Any]) -> None:
    result = login(env).execute("ana@example.org", PASSWORD, None, None)
    auth = authenticate(env)
    # Ana es ADMIN sin TOTP: aquí solo pasa donde se permite el alta del segundo factor.
    enrol = {"allow_account_setup": True}
    assert (
        auth.execute(result.session_token, None, mutating=False, **enrol).principal.email
        == "ana@example.org"
    )
    with pytest.raises(CsrfCheckFailed):
        auth.execute(result.session_token, None, mutating=True, **enrol)
    with pytest.raises(CsrfCheckFailed):
        auth.execute(result.session_token, "otro-token", mutating=True, **enrol)
    assert auth.execute(result.session_token, result.csrf_token, mutating=True, **enrol)


def test_admin_without_totp_can_only_enrol(env: dict[str, Any]) -> None:
    """ADR-0008: TOTP obligatorio para ADMIN; hasta configurarlo, el resto del panel se niega."""
    result = login(env).execute("ana@example.org", PASSWORD, None, None)
    with pytest.raises(MfaEnrollmentRequired):
        authenticate(env).execute(result.session_token, None, mutating=False)


def test_session_expires_after_inactivity(env: dict[str, Any]) -> None:
    result = login(env).execute("ana@example.org", PASSWORD, None, None)
    env["clock"].t += timedelta(minutes=31)
    with pytest.raises(NotAuthenticated):
        authenticate(env).execute(result.session_token, None, mutating=False)
    with pytest.raises(NotAuthenticated):
        authenticate(env).execute(None, None, mutating=False)
