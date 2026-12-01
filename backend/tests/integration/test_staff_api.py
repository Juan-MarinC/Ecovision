"""Gestión del personal de punta a punta (API_DESIGN §3.6, ADR-0008): un ADMIN con TOTP crea a una
persona, que entra con la contraseña temporal y debe cambiarla; roles, desactivación,
restablecimiento, salvaguardas y auditoría sin secretos."""

import time
from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from ecovision.bootstrap.api import create_app
from ecovision.modules.identity.domain.totp import STEP_S, code_at
from ecovision.shared.infrastructure.config import get_settings
from tests.integration.test_identity_api import PASSWORD, admin_email, client  # noqa: F401
from tests.integration.test_identity_mfa import secret_of
from tests.integration.test_moderation_api import territory_id
from tests.integration.test_reports_api import purge_territory_data, territory  # noqa: F401

pytestmark = pytest.mark.integration
NEW_PASSWORD = "tres gatos bailan en la loma"  # noqa: S105 - credencial sintética de test


def fresh_client(engine: Engine) -> TestClient:
    settings = get_settings().model_copy(
        update={"session_cookie_secure": False, "hash_salt": SecretStr(uuid4().hex)}
    )
    return TestClient(create_app(engine, settings))


def login(c: TestClient, email: str, password: str) -> dict[str, str]:
    r = c.post("/api/v1/admin/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"X-CSRF-Token": r.json()["csrf_token"]}


@pytest.fixture
def created(app_engine: Engine, territory: str) -> Iterator[list[str]]:  # noqa: F811
    """Correos de las personas que crea el test; se borran al terminar."""
    emails: list[str] = []
    yield emails
    purge_territory_data(territory)
    with app_engine.begin() as conn:
        for email in emails:
            uid = conn.execute(
                text("SELECT id FROM identity.users WHERE email = :e"), {"e": email}
            ).scalar_one_or_none()
            if uid is None:
                continue
            for table in ("sessions", "user_roles"):
                conn.execute(
                    text(f"DELETE FROM identity.{table} WHERE user_id = :u"),  # noqa: S608
                    {"u": uid},
                )
            conn.execute(text("DELETE FROM identity.users WHERE id = :u"), {"u": uid})


def test_staff_lifecycle(
    app_engine: Engine,
    client: TestClient,  # noqa: F811
    admin_email: str,  # noqa: F811
    territory: str,  # noqa: F811
    created: list[str],
) -> None:
    # ADMIN con segundo factor (obligatorio para usar el panel).
    csrf = login(client, admin_email, PASSWORD)
    secret = secret_of(
        client.post("/api/v1/admin/auth/mfa/setup", headers=csrf).json()["manual_key"]
    )
    code = code_at(secret, int(time.time()) // STEP_S)
    assert (
        client.post("/api/v1/admin/auth/mfa/confirm", json={"code": code}, headers=csrf).status_code
        == 204
    )

    commune = str(territory_id(app_engine, territory, "C1"))
    options = client.get("/api/v1/admin/territories").json()
    assert commune in {o["id"] for o in options}

    # Alta: contraseña temporal una sola vez, sin caché.
    email = f"test-{uuid4()}@example.org"
    created.append(email)
    body = {
        "email": email,
        "display_name": "Moderadora",
        "role": "MODERATOR",
        "territory_id": commune,
    }
    new = client.post("/api/v1/admin/users", json=body, headers=csrf)
    assert new.status_code == 201, new.text
    assert new.headers["cache-control"] == "no-store"
    user_id, temp = new.json()["id"], new.json()["temporary_password"]
    assert client.post("/api/v1/admin/users", json=body, headers=csrf).status_code == 409
    no_scope = client.post(
        "/api/v1/admin/users",
        json={**body, "email": f"x-{email}", "territory_id": None},
        headers=csrf,
    )
    assert no_scope.json()["code"] == "INVALID_ROLE_ASSIGNMENT"

    # La persona entra con la temporal: solo puede cambiarla.
    mod = fresh_client(app_engine)
    mod_csrf = login(mod, email, temp)
    assert mod.get("/api/v1/admin/auth/me").json()["password_change_required"] is True
    blocked = mod.get("/api/v1/admin/reports")
    assert (blocked.status_code, blocked.json()["code"]) == (403, "PASSWORD_CHANGE_REQUIRED")

    def change(current: str, new_pw: str) -> int:
        payload = {"current_password": current, "new_password": new_pw}
        return mod.post("/api/v1/admin/auth/password", json=payload, headers=mod_csrf).status_code

    assert change("no es la mía", NEW_PASSWORD) == 422
    assert change(temp, "Medellin2026!!") == 422  # común
    assert change(temp, NEW_PASSWORD) == 204
    assert mod.get("/api/v1/admin/auth/me").json()["password_change_required"] is False
    assert mod.get("/api/v1/admin/reports").status_code == 200
    stale = fresh_client(app_engine).post(
        "/api/v1/admin/auth/login", json={"email": email, "password": temp}
    )
    assert stale.status_code == 401  # la temporal ya no sirve
    forbidden = mod.get("/api/v1/admin/users")  # un moderador no gestiona personal
    assert (forbidden.status_code, forbidden.json()["code"]) == (403, "FORBIDDEN")

    # Directorio, roles y restablecimiento.
    staff = {u["email"]: u for u in client.get("/api/v1/admin/users").json()}
    person = staff[email]
    assert person["roles"][0]["role"] == "MODERATOR" and person["roles"][0][
        "territory_name"
    ].endswith("C1")
    assert "password_hash" not in person
    analyst = {"role": "ANALYST"}
    grant = client.post(f"/api/v1/admin/users/{user_id}/roles", json=analyst, headers=csrf)
    assert grant.status_code == 201
    dup = client.post(f"/api/v1/admin/users/{user_id}/roles", json=analyst, headers=csrf)
    assert dup.status_code == 409
    role_url = f"/api/v1/admin/users/{user_id}/roles/{grant.json()['id']}"
    assert client.delete(role_url, headers=csrf).status_code == 204
    assert client.delete(role_url, headers=csrf).status_code == 404

    reset = client.post(f"/api/v1/admin/users/{user_id}/password-reset", headers=csrf)
    assert reset.status_code == 200 and reset.headers["cache-control"] == "no-store"
    assert mod.get("/api/v1/admin/auth/me").status_code == 401  # sus sesiones se cerraron
    again = fresh_client(app_engine)
    login(again, email, reset.json()["temporary_password"])
    assert again.get("/api/v1/admin/auth/me").json()["password_change_required"] is True

    # Desactivar cierra el acceso; reactivar lo devuelve.
    url = f"/api/v1/admin/users/{user_id}"
    assert client.patch(url, json={"status": "DISABLED"}, headers=csrf).status_code == 204
    assert again.get("/api/v1/admin/auth/me").status_code == 401
    assert client.patch(url, json={"status": "ACTIVE"}, headers=csrf).status_code == 204

    # Salvaguardas sobre la propia cuenta del ADMIN.
    me = staff[admin_email]
    own = f"/api/v1/admin/users/{me['id']}"
    assert client.patch(own, json={"status": "DISABLED"}, headers=csrf).status_code == 409
    assert client.delete(f"{own}/roles/{me['roles'][0]['id']}", headers=csrf).status_code == 409
    assert client.post(f"{own}/password-reset", headers=csrf).status_code == 409

    # Auditoría completa y sin contraseñas.
    with app_engine.connect() as conn:
        rows = conn.execute(
            text("""SELECT action, after::text AS after FROM audit.audit_log
                    WHERE resource_id = :u ORDER BY occurred_at"""),
            {"u": user_id},
        ).all()
    actions = [r.action for r in rows]
    for action in (
        "USER_CREATED",
        "PASSWORD_CHANGED",
        "ROLE_GRANTED",
        "ROLE_REVOKED",
        "PASSWORD_RESET",
        "USER_DISABLED",
        "USER_ENABLED",
    ):
        assert action in actions, action
    assert all(temp not in (r.after or "") and NEW_PASSWORD not in (r.after or "") for r in rows)
