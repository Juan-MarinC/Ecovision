"""Indicadores con definición (RN-31: los pendientes no son puntos críticos), prioridad de la
cola para residuos especiales (RN-29) y señales de limpieza en el panel (RN-13)."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine

from ecovision.bootstrap.api import create_app
from ecovision.shared.infrastructure.config import get_settings
from tests.integration.test_moderation_api import (  # noqa: F401
    moderators,
    staff_client,
    territory_id,
)
from tests.integration.test_reports_api import INSIDE_A, post_report, territory  # noqa: F401

pytestmark = pytest.mark.integration


def values(body: dict[str, object]) -> dict[str, int]:
    indicators = body["indicators"]
    assert isinstance(indicators, list)
    assert all(i["definition"] for i in indicators)  # cada cifra explica qué cuenta
    return {i["code"]: i["value"] for i in indicators}


def test_indicators_priority_and_cleanup_signals(
    app_engine: Engine,
    territory: str,  # noqa: F811
    moderators: dict[str, str],  # noqa: F811
) -> None:
    settings = get_settings().model_copy(update={"hash_salt": SecretStr(uuid4().hex)})
    citizen = TestClient(create_app(app_engine, settings))
    mod, csrf = staff_client(app_engine, moderators["commune"])
    first, special, accepted = (
        post_report(citizen, str(uuid4()), INSIDE_A, **extra).json()["public_code"]
        for extra in ({}, {"category_code": "SPECIAL_HAZARDOUS"}, {})
    )
    c1 = str(territory_id(app_engine, territory, "C1"))

    # RN-29: los residuos especiales van primero aunque no sean los más recientes; el cursor
    # respeta ese orden página a página.
    pages, cursor = [], None
    while True:
        params = {"limit": "1", **({"cursor": cursor} if cursor else {})}
        body = mod.get("/api/v1/admin/reports", params=params).json()
        pages += [(i["public_code"], i["special"]) for i in body["items"]]
        cursor = body["next_cursor"]
        if not cursor:
            break
    ours = [p for p in pages if p[0] in {first, special, accepted}]
    assert ours == [(special, True), (accepted, False), (first, False)]
    bad = mod.get("/api/v1/admin/reports", params={"cursor": "x.2026"})
    assert bad.status_code == 422

    ids = {i["public_code"]: i["id"] for i in mod.get("/api/v1/admin/reports").json()["items"]}
    r = mod.post(
        f"/api/v1/admin/reports/{ids[accepted]}/decisions",
        json={"decision": "ACCEPT", "point_mode": "NEW"},
        headers={**csrf, "If-Match": '"1"'},
    )
    assert r.status_code == 200, r.text
    point_id = mod.get(f"/api/v1/admin/reports/{ids[accepted]}").json()["critical_point_id"]
    iv = mod.post(
        "/api/v1/admin/interventions",
        json={"critical_point_id": point_id, "responsible_name": "JAC"},
        headers=csrf,
    ).json()
    mod.post(f"/api/v1/admin/interventions/{iv['id']}/start", headers=csrf)

    # Portada: cifras sencillas con su definición; los pendientes no cuentan como lugares.
    public = citizen.get("/api/v1/summary", params={"territory_id": c1})
    assert public.headers["cache-control"] == "public, max-age=60"
    assert values(public.json()) == {
        "ACTIVE_CRITICAL_POINTS": 1,
        "RECOVERED_PLACES": 0,
        "REPORTS_LAST_7_DAYS": 3,
    }

    # Panel: dentro del alcance del moderador.
    dashboard = mod.get("/api/v1/admin/analytics/dashboard").json()
    assert {
        k: v
        for k, v in values(dashboard).items()
        if k != "REPORTS_RECEIVED"  # incluye otros barrios de la comuna, si los hubiera
    } == {
        "ACTIVE_CRITICAL_POINTS": 1,
        "PENDING_VERIFICATION": 2,
        "INTERVENTIONS_IN_PROGRESS": 1,
        "RECOVERED_PLACES": 0,
    }
    assert {r["public_code"] for r in dashboard["recent_reports"]} >= {first, special, accepted}

    other, _ = staff_client(app_engine, moderators["other"])
    assert values(other.get("/api/v1/admin/analytics/dashboard").json())["REPORTS_RECEIVED"] == 0
    assert (
        other.get("/api/v1/admin/analytics/dashboard", params={"territory_id": c1}).status_code
        == 403
    )
    assert citizen.get("/api/v1/admin/analytics/dashboard").status_code == 401

    # RN-13: un "parece limpio" no cambia el estado, pero aparece como señal en el panel.
    point_code = citizen.get(f"/api/v1/reports/{accepted}").json()["critical_point_code"]
    v = citizen.post(
        f"/api/v1/critical-points/{point_code}/validations",
        data={"kind": "APPEARS_CLEAN", "device_id": "device-cccc"},
    )
    assert v.status_code == 201, v.text
    points = mod.get("/api/v1/admin/critical-points").json()["items"]
    mine = next(p for p in points if p["id"] == point_id)
    assert (mine["status"], mine["cleanup_signals"]) == ("IN_INTERVENTION", 1)
