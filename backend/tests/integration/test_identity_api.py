"""Flujo real de autenticación del personal contra PostgreSQL: cookie, CSRF, bloqueo y auditoría."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from ecovision.bootstrap.api import create_app
from ecovision.modules.identity.application.use_cases import CreateStaffUser
from ecovision.modules.identity.domain.model import Role, RoleAssignment
from ecovision.modules.identity.infrastructure.aes_cipher import AesGcmCipher
from ecovision.modules.identity.infrastructure.argon2_hasher import Argon2Hasher
from ecovision.modules.identity.infrastructure.postgres_repositories import (
    PostgresStaffUserRepository,
)
from ecovision.shared.infrastructure.audit_sql import SqlAuditLog
from ecovision.shared.infrastructure.config import get_settings
from ecovision.shared.kernel import SystemClock

pytestmark = pytest.mark.integration
PASSWORD = "cielo verde sobre Castilla"  # noqa: S105 - credencial sintética de test
CIPHER = AesGcmCipher(get_settings().mfa_encryption_key.get_secret_value())


@pytest.fixture
def admin_email(app_engine: Engine) -> Iterator[str]:
    email = f"test-{uuid4()}@example.org"  # usuario sintético, se borra al terminar
    with app_engine.begin() as conn:
        CreateStaffUser(
            PostgresStaffUserRepository(conn), Argon2Hasher(), SqlAuditLog(conn), SystemClock()
        ).execute(email, PASSWORD, "Test", RoleAssignment(Role.ADMIN))
    yield email
    with app_engine.begin() as conn:
        uid = conn.execute(
            text("SELECT id FROM identity.users WHERE email = :e"), {"e": email}
        ).scalar_one()
        for table in ("sessions", "user_roles"):
            conn.execute(
                text(f"DELETE FROM identity.{table} WHERE user_id = :u"),  # noqa: S608
                {"u": uid},
            )
        conn.execute(text("DELETE FROM identity.users WHERE id = :u"), {"u": uid})


@pytest.fixture
def client(app_engine: Engine) -> TestClient:
    base = get_settings()
    settings = base.model_copy(
        update={"session_cookie_secure": False, "hash_salt": SecretStr(uuid4().hex)}
    )
    return TestClient(create_app(app_engine, settings))


def test_login_me_logout_flow(client: TestClient, admin_email: str, app_engine: Engine) -> None:
    response = client.post(
        "/api/v1/admin/auth/login", json={"email": admin_email.upper(), "password": PASSWORD}
    )
    assert response.status_code == 200
    set_cookie = response.headers["set-cookie"].lower()
    assert "httponly" in set_cookie and "samesite=strict" in set_cookie
    assert "path=/api/v1/admin" in set_cookie
    csrf = response.json()["csrf_token"]
    assert response.json()["user"]["roles"][0]["role"] == "ADMIN"

    assert client.get("/api/v1/admin/auth/me").json()["email"] == admin_email

    # La auditoría del login guarda el mismo request_id que vio el cliente (trazabilidad).
    rid = response.headers["x-request-id"]
    with app_engine.connect() as conn:
        audited = conn.execute(
            text("""SELECT count(*) FROM audit.audit_log
            WHERE action = 'LOGIN_SUCCEEDED' AND request_id = :r"""),
            {"r": rid},
        ).scalar_one()
    assert audited == 1

    no_csrf = client.post("/api/v1/admin/auth/logout")
    assert no_csrf.status_code == 403
    assert no_csrf.json()["code"] == "CSRF_FAILED"

    token = response.cookies["ev_session"]
    assert (
        client.post("/api/v1/admin/auth/logout", headers={"X-CSRF-Token": csrf}).status_code == 204
    )
    # Reenvía la cookie antigua a propósito: la sesión debe estar revocada en el servidor.
    client.cookies.set("ev_session", token, path="/api/v1/admin")
    assert client.get("/api/v1/admin/auth/me").status_code == 401


def test_failed_logins_persist_and_lock_the_account(
    client: TestClient, admin_email: str, app_engine: Engine
) -> None:
    for _ in range(5):
        bad = client.post(
            "/api/v1/admin/auth/login",
            json={"email": admin_email, "password": "contraseña equivocada"},
        )
        assert bad.status_code == 401
        assert bad.json()["code"] == "INVALID_CREDENTIALS"

    locked = client.post(
        "/api/v1/admin/auth/login", json={"email": admin_email, "password": PASSWORD}
    )
    assert locked.status_code == 401  # bloqueada aunque la contraseña sea correcta

    with app_engine.connect() as conn:
        row = conn.execute(
            text("""
            SELECT u.failed_logins, u.locked_until IS NOT NULL AS locked,
                   (SELECT count(*) FROM audit.audit_log a
                     WHERE a.actor_id = u.id AND a.action = 'LOGIN_FAILED') AS audited
            FROM identity.users u WHERE u.email = :e"""),
            {"e": admin_email},
        ).one()
    assert (row.failed_logins, row.locked, row.audited) == (5, True, 6)


def test_unknown_email_gets_the_same_generic_error(client: TestClient) -> None:
    r = client.post(
        "/api/v1/admin/auth/login",
        json={"email": f"nadie-{uuid4()}@example.org", "password": PASSWORD},
    )
    assert r.status_code == 401 and r.json()["code"] == "INVALID_CREDENTIALS"


def test_me_without_session_is_401(client: TestClient) -> None:
    assert client.get("/api/v1/admin/auth/me").status_code == 401


def test_parallel_failed_logins_cannot_bypass_the_lockout(
    admin_email: str, app_engine: Engine
) -> None:
    """Intentos simultáneos contra la misma cuenta: no se pierden incrementos del contador y,
    una vez bloqueada, ningún intento más llega a probar la contraseña."""
    from concurrent.futures import ThreadPoolExecutor

    from ecovision.bootstrap.identity import SqlIdentityGateway
    from ecovision.modules.identity.domain.model import InvalidCredentials

    gateway = SqlIdentityGateway(app_engine, uuid4().bytes, Argon2Hasher(), CIPHER)

    def attempt(_: int) -> None:
        with pytest.raises(InvalidCredentials):
            gateway.login(admin_email, "contraseña equivocada", None, None)

    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(attempt, range(10)))

    with app_engine.connect() as conn:
        row = conn.execute(
            text("""
            SELECT u.failed_logins,
                   (SELECT count(*) FROM audit.audit_log a WHERE a.actor_id = u.id
                     AND a.action = 'LOGIN_FAILED' AND a.after->>'reason' = 'bad_password')
                     AS password_checks
            FROM identity.users u WHERE u.email = :e"""),
            {"e": admin_email},
        ).one()
    assert row.failed_logins == 5
    assert row.password_checks == 5  # los otros 5 se rechazan por bloqueo, sin probar la clave


def test_login_is_rate_limited_per_ip(client: TestClient) -> None:
    """API_DESIGN §5: 10 intentos por IP cada 15 min, contra cualquier cuenta."""
    for _ in range(10):
        r = client.post(
            "/api/v1/admin/auth/login",
            json={"email": f"nadie-{uuid4()}@example.org", "password": PASSWORD},
        )
        assert r.status_code == 401
    limited = client.post(
        "/api/v1/admin/auth/login", json={"email": "otra@example.org", "password": PASSWORD}
    )
    assert limited.status_code == 429
    assert limited.json()["code"] == "RATE_LIMITED"
    assert 0 < int(limited.headers["retry-after"]) <= 15 * 60


def test_rate_counter_is_atomic_under_concurrency(app_engine: Engine) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from datetime import UTC, datetime

    from ecovision.shared.infrastructure.rate_counter_sql import SqlRateCounter

    key, window = f"test-{uuid4()}", datetime(2026, 1, 1, tzinfo=UTC)

    def hit(_: int) -> int:
        with app_engine.begin() as conn:
            return SqlRateCounter(conn).increment(key, window)

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = sorted(pool.map(hit, range(20)))
    assert results == list(range(1, 21))  # ningún incremento perdido ni repetido
    with app_engine.begin() as conn:
        conn.execute(
            text("DELETE FROM shared.rate_limit_buckets WHERE bucket_key = :k"), {"k": key}
        )


def test_unknown_ip_does_not_share_one_bucket_across_accounts(app_engine: Engine) -> None:
    """Sin IP del cliente, un atacante no puede agotar un contador común y bloquear a todos:
    el límite se aplica por cuenta."""
    from ecovision.bootstrap.identity import SqlIdentityGateway
    from ecovision.modules.identity.domain.model import InvalidCredentials
    from ecovision.shared.anti_abuse import RateLimited

    gateway = SqlIdentityGateway(app_engine, uuid4().bytes, Argon2Hasher(), CIPHER)
    for _ in range(12):  # muchas cuentas distintas sin IP: ninguna queda limitada
        with pytest.raises(InvalidCredentials):
            gateway.login(f"nadie-{uuid4()}@example.org", "x", None, None)

    target = f"nadie-{uuid4()}@example.org"
    for _ in range(10):
        with pytest.raises(InvalidCredentials):
            gateway.login(target, "x", None, None)
    with pytest.raises(RateLimited):  # la misma cuenta sí se limita
        gateway.login(target, "x", None, None)
