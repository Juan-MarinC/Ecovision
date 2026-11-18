"""TOTP obligatorio para ADMIN (ADR-0008) de punta a punta: alta, login en dos pasos, repetición,
bloqueo por códigos erróneos, secreto cifrado en la BD y recuperación por CLI."""

import base64
import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from ecovision.modules.identity.application.use_cases import ResetMfa
from ecovision.modules.identity.domain.totp import STEP_S, code_at
from ecovision.modules.identity.infrastructure.postgres_repositories import (
    PostgresSessionRepository,
    PostgresStaffUserRepository,
)
from ecovision.shared.infrastructure.audit_sql import SqlAuditLog
from ecovision.shared.kernel import SystemClock
from tests.integration.test_identity_api import PASSWORD, admin_email, client  # noqa: F401

pytestmark = pytest.mark.integration


def secret_of(manual_key: str) -> bytes:
    key = manual_key.replace(" ", "")
    return base64.b32decode(key + "=" * (-len(key) % 8))


def user_row(engine: Engine, email: str) -> dict[str, object]:
    with engine.connect() as conn:
        row = conn.execute(
            text("""SELECT failed_logins, mfa_secret_enc, mfa_last_step FROM identity.users
                    WHERE email = :e"""),
            {"e": email},
        ).one()
    return dict(row._mapping)


def test_admin_mfa_enrollment_and_two_step_login(
    client: TestClient,  # noqa: F811
    admin_email: str,  # noqa: F811
    app_engine: Engine,
) -> None:
    def login(code: str | None = None) -> object:
        body = {"email": admin_email, "password": PASSWORD, **({"totp_code": code} if code else {})}
        return client.post("/api/v1/admin/auth/login", json=body)

    # 1. Un ADMIN sin segundo factor entra, pero solo puede configurarlo.
    first = login()
    assert first.status_code == 200  # type: ignore[attr-defined]
    csrf = {"X-CSRF-Token": first.json()["csrf_token"]}  # type: ignore[attr-defined]
    me = client.get("/api/v1/admin/auth/me").json()
    assert (me["mfa_required"], me["mfa_enabled"]) == (True, False)
    blocked = client.get("/api/v1/admin/reports")
    assert (blocked.status_code, blocked.json()["code"]) == (403, "MFA_ENROLLMENT_REQUIRED")

    # 2. Alta: el secreto pendiente solo se activa con un código válido.
    setup = client.post("/api/v1/admin/auth/mfa/setup", headers=csrf)
    assert setup.status_code == 200 and setup.headers["cache-control"] == "no-store"
    secret = secret_of(setup.json()["manual_key"])
    assert setup.json()["otpauth_uri"].startswith("otpauth://totp/")
    bad = client.post("/api/v1/admin/auth/mfa/confirm", json={"code": "000000"}, headers=csrf)
    assert bad.status_code == 422
    step = int(time.time()) // STEP_S
    ok = client.post(
        "/api/v1/admin/auth/mfa/confirm", json={"code": code_at(secret, step)}, headers=csrf
    )
    assert ok.status_code == 204, ok.text
    assert client.get("/api/v1/admin/auth/me").json()["mfa_enabled"] is True
    assert client.get("/api/v1/admin/reports").status_code == 200

    # El secreto se guarda cifrado (AES-GCM), nunca en claro.
    row = user_row(app_engine, admin_email)
    stored = bytes(row["mfa_secret_enc"])  # type: ignore[arg-type]
    assert secret not in stored and stored[:1] == b"\x01"

    # 3. Login en dos pasos. Sin código: se pide, sin contar como fallo.
    client.post("/api/v1/admin/auth/logout", headers=csrf)
    missing = login()
    assert missing.json()["code"] == "MFA_REQUIRED"  # type: ignore[attr-defined]
    assert user_row(app_engine, admin_email)["failed_logins"] == 0
    # El código ya usado al activarlo no vuelve a servir (repetición) y cuenta como fallo.
    replay = login(code_at(secret, step))
    assert (replay.status_code, replay.json()["code"]) == (401, "MFA_INVALID")  # type: ignore[attr-defined]
    assert user_row(app_engine, admin_email)["failed_logins"] == 1
    good = login(code_at(secret, step + 1))  # dentro del margen de ±30 s
    assert good.status_code == 200, good.text  # type: ignore[attr-defined]
    # La respuesta del login ya indica el TOTP activo (el panel no debe volver a pedir el alta).
    assert good.json()["user"]["mfa_enabled"] is True  # type: ignore[attr-defined]
    assert user_row(app_engine, admin_email)["failed_logins"] == 0
    again = login(code_at(secret, step + 1))
    assert again.json()["code"] == "MFA_INVALID"  # type: ignore[attr-defined]

    # 4. Recuperación por CLI (teléfono perdido): vuelve a pedir el alta.
    with app_engine.begin() as conn:
        ResetMfa(
            PostgresStaffUserRepository(conn),
            PostgresSessionRepository(conn),
            SqlAuditLog(conn),
            SystemClock(),
        ).execute(admin_email)
    assert user_row(app_engine, admin_email)["mfa_secret_enc"] is None
    after_reset = login()
    assert after_reset.status_code == 200  # type: ignore[attr-defined]
    assert client.get("/api/v1/admin/reports").json()["code"] == "MFA_ENROLLMENT_REQUIRED"
    with app_engine.connect() as conn:
        actions = set(
            conn.execute(
                text("""SELECT a.action FROM audit.audit_log a JOIN identity.users u
                        ON u.id = a.resource_id WHERE u.email = :e"""),
                {"e": admin_email},
            ).scalars()
        )
    assert {"MFA_ENABLED", "MFA_RESET"} <= actions


def test_five_wrong_codes_lock_the_account(
    client: TestClient,  # noqa: F811
    admin_email: str,  # noqa: F811
    app_engine: Engine,
) -> None:
    """Fuerza bruta de 6 dígitos: tras 5 códigos erróneos, ni el código correcto entra."""
    csrf = {
        "X-CSRF-Token": client.post(
            "/api/v1/admin/auth/login", json={"email": admin_email, "password": PASSWORD}
        ).json()["csrf_token"]
    }
    secret = secret_of(
        client.post("/api/v1/admin/auth/mfa/setup", headers=csrf).json()["manual_key"]
    )
    step = int(time.time()) // STEP_S
    client.post(
        "/api/v1/admin/auth/mfa/confirm", json={"code": code_at(secret, step)}, headers=csrf
    )
    body = {"email": admin_email, "password": PASSWORD}
    for _ in range(5):
        r = client.post("/api/v1/admin/auth/login", json={**body, "totp_code": "000000"})
        assert r.status_code == 401
    locked = client.post(
        "/api/v1/admin/auth/login", json={**body, "totp_code": code_at(secret, step + 1)}
    )
    assert locked.json()["code"] == "INVALID_CREDENTIALS"  # bloqueada, sin revelar el motivo


def test_enrolling_does_not_promote_sessions_opened_without_a_code(
    app_engine: Engine,
    admin_email: str,  # noqa: F811
) -> None:
    """Revisión de seguridad: alguien con la contraseña abre sesión ANTES del alta. Cuando la
    persona activa el TOTP en su propia sesión, la del intruso no debe ganar acceso completo."""
    from pydantic import SecretStr

    from ecovision.bootstrap.api import create_app
    from ecovision.shared.infrastructure.config import get_settings

    def new_client() -> TestClient:
        settings = get_settings().model_copy(
            update={"session_cookie_secure": False, "hash_salt": SecretStr(str(time.time_ns()))}
        )
        return TestClient(create_app(app_engine, settings))

    owner, intruder = new_client(), new_client()
    body = {"email": admin_email, "password": PASSWORD}
    csrf = {"X-CSRF-Token": owner.post("/api/v1/admin/auth/login", json=body).json()["csrf_token"]}
    intruder.post("/api/v1/admin/auth/login", json=body)
    assert intruder.get("/api/v1/admin/reports").status_code == 403  # solo puede hacer el alta

    secret = secret_of(
        owner.post("/api/v1/admin/auth/mfa/setup", headers=csrf).json()["manual_key"]
    )
    code = code_at(secret, int(time.time()) // STEP_S)
    assert (
        owner.post("/api/v1/admin/auth/mfa/confirm", json={"code": code}, headers=csrf).status_code
        == 204
    )

    assert owner.get("/api/v1/admin/reports").status_code == 200
    # La sesión del intruso se cerró al activar el TOTP: no hereda el segundo factor.
    assert intruder.get("/api/v1/admin/reports").status_code == 401
    assert intruder.get("/api/v1/admin/auth/me").status_code == 401
