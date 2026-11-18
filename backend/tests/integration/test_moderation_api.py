"""Moderación de punta a punta por HTTP: RBAC territorial, If-Match, candidatos a duplicado,
apertura del punto crítico (RN-10) y auditoría, contra PostgreSQL, PostGIS y SeaweedFS."""

from collections.abc import Iterator
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from ecovision.bootstrap.api import create_app
from ecovision.modules.identity.application.use_cases import CreateStaffUser
from ecovision.modules.identity.domain.model import Role, RoleAssignment
from ecovision.modules.identity.infrastructure.argon2_hasher import Argon2Hasher
from ecovision.modules.identity.infrastructure.postgres_repositories import (
    PostgresStaffUserRepository,
)
from ecovision.shared.infrastructure.audit_sql import SqlAuditLog
from ecovision.shared.infrastructure.config import get_settings
from ecovision.shared.kernel import SystemClock
from tests.integration.test_reports_api import (  # noqa: F401
    INSIDE_A,
    INSIDE_B,
    post_report,
    purge_territory_data,
    territory,
)

pytestmark = pytest.mark.integration
PASSWORD = "cielo verde sobre Castilla"  # noqa: S105 - credencial sintética de test


def territory_id(engine: Engine, source: str, code: str) -> UUID:
    with engine.connect() as conn:
        return conn.execute(
            text("""SELECT t.id FROM geo.territories t JOIN geo.data_sources s
                    ON s.id = t.source_id WHERE s.name = :n AND t.official_code = :c
                    AND t.valid_to IS NULL"""),
            {"n": source, "c": code},
        ).scalar_one()


@pytest.fixture
def moderators(app_engine: Engine, territory: str) -> Iterator[dict[str, str]]:  # noqa: F811
    """Uno con alcance en la comuna C1 (cubre el barrio A) y otro solo en el barrio B."""
    emails = {
        "commune": (f"test-{uuid4()}@example.org", territory_id(app_engine, territory, "C1")),
        "other": (f"test-{uuid4()}@example.org", territory_id(app_engine, territory, "B")),
    }
    with app_engine.begin() as conn:
        for email, scope in emails.values():
            CreateStaffUser(
                PostgresStaffUserRepository(conn), Argon2Hasher(), SqlAuditLog(conn), SystemClock()
            ).execute(email, PASSWORD, "Test", RoleAssignment(Role.MODERATOR, territory_id=scope))
    yield {k: v[0] for k, v in emails.items()}
    purge_territory_data(territory)  # lo creado por ellos referencia a sus usuarios
    with app_engine.begin() as conn:
        for email, _ in emails.values():
            uid = conn.execute(
                text("SELECT id FROM identity.users WHERE email = :e"), {"e": email}
            ).scalar_one()
            conn.execute(text("DELETE FROM identity.sessions WHERE user_id = :u"), {"u": uid})
            conn.execute(text("DELETE FROM identity.user_roles WHERE user_id = :u"), {"u": uid})
            conn.execute(text("DELETE FROM identity.users WHERE id = :u"), {"u": uid})


def staff_client(engine: Engine, email: str) -> tuple[TestClient, dict[str, str]]:
    settings = get_settings().model_copy(
        update={"session_cookie_secure": False, "hash_salt": SecretStr(uuid4().hex)}
    )
    client = TestClient(create_app(engine, settings))
    r = client.post("/api/v1/admin/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return client, {"X-CSRF-Token": r.json()["csrf_token"]}


def test_moderation_flow_with_territorial_scope(
    app_engine: Engine,
    territory: str,  # noqa: F811
    moderators: dict[str, str],
) -> None:
    citizen = TestClient(
        create_app(
            app_engine, get_settings().model_copy(update={"hash_salt": SecretStr(uuid4().hex)})
        )
    )
    codes = [post_report(citizen, str(uuid4()), INSIDE_A).json()["public_code"] for _ in range(2)]

    mod, csrf = staff_client(app_engine, moderators["commune"])
    items = mod.get("/api/v1/admin/reports").json()["items"]
    by_code = {i["public_code"]: i["id"] for i in items}
    first, second = by_code[codes[0]], by_code[codes[1]]

    detail = mod.get(f"/api/v1/admin/reports/{first}")
    assert detail.status_code == 200 and detail.headers["etag"] == '"1"'
    body = detail.json()
    assert second in [c["id"] for c in body["duplicate_candidates"]]  # RN-09: mismo lugar
    photo = mod.get(body["photos"][0]["url"])
    assert photo.status_code == 200 and photo.headers["content-type"] == "image/jpeg"
    assert photo.headers["cache-control"] == "private, no-store"

    review = f"/api/v1/admin/reports/{first}/review"
    assert mod.post(review, headers=csrf).status_code == 428  # sin If-Match
    assert mod.post(review, headers={**csrf, "If-Match": '"1"'}).json()["status"] == "UNDER_REVIEW"

    decisions = f"/api/v1/admin/reports/{first}/decisions"
    accept = {"decision": "ACCEPT", "point_mode": "NEW"}
    stale = mod.post(decisions, json=accept, headers={**csrf, "If-Match": '"1"'})
    assert stale.status_code == 412  # otro moderador ya lo había cambiado
    ok = mod.post(decisions, json=accept, headers={**csrf, "If-Match": '"2"'})
    assert ok.json() == {"status": "ACCEPTED", "version": 3}
    again = mod.post(decisions, json=accept, headers={**csrf, "If-Match": '"3"'})
    assert again.status_code == 409  # ya aceptado: transición inválida

    # El segundo reporte ve el punto recién abierto y se une al primero como duplicado.
    near = mod.get(f"/api/v1/admin/reports/{second}").json()["nearby_points"]
    assert [p["suggested_mode"] for p in near] == ["LINK"]
    dup = mod.post(
        f"/api/v1/admin/reports/{second}/decisions",
        json={"decision": "MARK_DUPLICATE", "duplicate_of": first},
        headers={**csrf, "If-Match": '"1"'},
    )
    assert dup.json()["status"] == "DUPLICATE"
    assert citizen.get(f"/api/v1/reports/{codes[1]}").json()["status"]["code"] == "MERGED"

    with app_engine.connect() as conn:
        point = conn.execute(
            text("""SELECT p.id, p.status, p.public_code FROM monitoring.critical_points p
                    JOIN reports.reports r ON r.critical_point_id = p.id WHERE r.id = :id"""),
            {"id": first},
        ).one()
        actions = set(
            conn.execute(
                text("SELECT action FROM audit.audit_log WHERE resource_id = ANY(:ids)"),
                {"ids": [UUID(first), UUID(second)]},
            ).scalars()
        )
    assert point.status == "CONFIRMED" and point.public_code.startswith("PC-")
    assert {"REPORT_REVIEW", "REPORT_ACCEPT", "REPORT_MARK_DUPLICATE"} <= actions

    # Un moderador del barrio B no ve ni decide sobre reportes del barrio A.
    other, other_csrf = staff_client(app_engine, moderators["other"])
    assert first not in [i["id"] for i in other.get("/api/v1/admin/reports").json()["items"]]
    assert other.get(f"/api/v1/admin/reports/{first}").status_code == 403
    assert other.get(f"/api/v1/admin/reports/{first}/photos/{uuid4()}").status_code == 403

    # Ni por la puerta de atrás: su reporte de B no puede tocar un punto o reporte de A (IDOR).
    with app_engine.begin() as conn:
        conn.execute(
            text("UPDATE geo.territories SET reporting_enabled = true WHERE id = :id"),
            {"id": territory_id(app_engine, territory, "B")},
        )
    code_b = post_report(citizen, str(uuid4()), INSIDE_B).json()["public_code"]
    in_b = {i["public_code"]: i["id"] for i in other.get("/api/v1/admin/reports").json()["items"]}
    url_b = f"/api/v1/admin/reports/{in_b[code_b]}/decisions"
    headers = {**other_csrf, "If-Match": '"1"'}
    for body in (
        {"decision": "ACCEPT", "point_mode": "LINK", "point_id": str(point.id)},
        {"decision": "ACCEPT", "point_mode": "REOPEN", "point_id": str(point.id)},
        {"decision": "MARK_DUPLICATE", "duplicate_of": first},
    ):
        assert other.post(url_b, json=body, headers=headers).status_code == 403


def test_admin_reports_require_a_session(app_engine: Engine) -> None:
    client = TestClient(create_app(app_engine))
    assert client.get("/api/v1/admin/reports").status_code == 401
