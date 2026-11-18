"""Ciclo de vida completo por HTTP (criterio de aceptación de F4): reporte → aceptación → punto
rojo → intervención → limpieza por verificar → verificación → verde → nuevo reporte → reapertura
con reincidencia 1. Contra PostgreSQL, PostGIS y SeaweedFS reales."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from ecovision.bootstrap.api import create_app
from ecovision.shared.infrastructure.config import get_settings
from tests.integration.test_moderation_api import moderators, staff_client  # noqa: F401
from tests.integration.test_reports_api import INSIDE_A, post_report, territory  # noqa: F401
from tests.unit.test_image_sanitizer import jpeg_with_gps_and_orientation

pytestmark = pytest.mark.integration


def photo(phase: str) -> dict[str, object]:
    return {
        "files": {"photo": ("foto.jpg", jpeg_with_gps_and_orientation(), "image/jpeg")},
        "data": {"phase": phase},
    }


def test_critical_point_lifecycle_end_to_end(
    app_engine: Engine,
    territory: str,  # noqa: F811
    moderators: dict[str, str],  # noqa: F811
) -> None:
    citizen = TestClient(
        create_app(
            app_engine, get_settings().model_copy(update={"hash_salt": SecretStr(uuid4().hex)})
        )
    )
    mod, csrf = staff_client(app_engine, moderators["commune"])

    def accept(code: str, **body: object) -> str:
        items = mod.get("/api/v1/admin/reports").json()["items"]
        report_id = next(i["id"] for i in items if i["public_code"] == code)
        r = mod.post(
            f"/api/v1/admin/reports/{report_id}/decisions",
            json={"decision": "ACCEPT", **body},
            headers={**csrf, "If-Match": '"1"'},
        )
        assert r.status_code == 200, r.text
        return str(mod.get(f"/api/v1/admin/reports/{report_id}").json()["critical_point_id"])

    def point(pid: str) -> dict[str, object]:
        r = mod.get(f"/api/v1/admin/critical-points/{pid}")
        assert r.status_code == 200, r.text
        body: dict[str, object] = r.json()
        return body

    # 1. Reporte aceptado → punto rojo.
    first = post_report(citizen, str(uuid4()), INSIDE_A).json()["public_code"]
    pid = accept(first, point_mode="NEW")
    p = point(pid)
    assert (p["status"], p["version"]) == ("CONFIRMED", 1)
    assert p["public_status"]["color"] == "red"  # type: ignore[index]
    assert [r["public_code"] for r in p["reports"]] == [first]  # type: ignore[attr-defined]

    # 2. Intervención: registrar, iniciar → "En limpieza".
    iv = mod.post(
        "/api/v1/admin/interventions",
        json={"critical_point_id": pid, "responsible_name": "JAC Tejelo"},
        headers=csrf,
    )
    assert iv.status_code == 201, iv.text
    iv_url = f"/api/v1/admin/interventions/{iv.json()['id']}"
    assert mod.post(f"{iv_url}/start", headers=csrf).json()["status"] == "IN_PROGRESS"
    assert point(pid)["status"] == "IN_INTERVENTION"

    # 3. Completar exige foto de después (RN-19) → "Limpieza por verificar".
    done = f"{iv_url}/complete"
    missing = mod.post(done, json={}, headers=csrf)
    assert (missing.status_code, missing.json()["code"]) == (422, "MISSING_AFTER_PHOTO")
    before = mod.post(f"{iv_url}/media", headers=csrf, **photo("BEFORE")).json()["id"]  # type: ignore[arg-type]
    after = mod.post(f"{iv_url}/media", headers=csrf, **photo("AFTER")).json()["id"]  # type: ignore[arg-type]
    assert (
        mod.post(done, json={"observations": "Se retiraron 3 m³"}, headers=csrf).status_code == 200
    )
    p = point(pid)
    assert (p["status"], p["version"]) == ("CLEANUP_PENDING_VERIFICATION", 3)
    evidence_url = p["interventions"][0]["photos"][1]["url"]  # type: ignore[index]
    assert p["interventions"][0]["photos"][1]["moderation_status"] == "PENDING"  # type: ignore[index]
    assert mod.get(evidence_url).headers["content-type"] == "image/jpeg"

    # 4. Verificación (RN-12): If-Match obligatorio y solo fotos de después → verde.
    verify = f"/api/v1/admin/critical-points/{pid}/cleanup-verification"
    approve = {"decision": "APPROVED", "evidence_media_ids": [after]}
    assert mod.post(verify, json=approve, headers=csrf).status_code == 428
    wrong = {"decision": "APPROVED", "evidence_media_ids": [before]}
    assert mod.post(verify, json=wrong, headers={**csrf, "If-Match": '"3"'}).status_code == 422
    ok = mod.post(verify, json=approve, headers={**csrf, "If-Match": '"3"'})
    assert ok.json()["public_status"]["label"] == "Limpieza verificada"
    assert point(pid)["verifications"][0]["evidence"] == [after]  # type: ignore[index]

    # El moderador de otro barrio no ve el punto ni registra intervenciones en él.
    other, other_csrf = staff_client(app_engine, moderators["other"])
    assert other.get(f"/api/v1/admin/critical-points/{pid}").status_code == 403
    assert other.get(evidence_url).status_code == 403
    foreign = other.post(
        "/api/v1/admin/interventions",
        json={"critical_point_id": pid, "responsible_name": "X"},
        headers=other_csrf,
    )
    assert foreign.status_code == 403

    # 5. El problema vuelve: nuevo reporte, se propone reabrir y la reincidencia sube a 1.
    second = post_report(citizen, str(uuid4()), INSIDE_A).json()["public_code"]
    items = mod.get("/api/v1/admin/reports").json()["items"]
    second_id = next(i["id"] for i in items if i["public_code"] == second)
    near = mod.get(f"/api/v1/admin/reports/{second_id}").json()["nearby_points"]
    assert [(n["id"], n["suggested_mode"]) for n in near] == [(pid, "REOPEN")]
    assert accept(second, point_mode="REOPEN", point_id=pid) == pid
    p = point(pid)
    assert (p["status"], p["recurrence_count"]) == ("CONFIRMED", 1)

    # Todo cambio de estado deja historial y auditoría.
    reasons = [h["reason_code"] for h in p["history"]]  # type: ignore[attr-defined]
    assert reasons == [
        "OPENED",
        "START_INTERVENTION",
        "COMPLETE_INTERVENTION",
        "CLEANUP_APPROVED",
        "RECURRENCE",
    ]
    with app_engine.connect() as conn:
        actions = set(
            conn.execute(
                text("""SELECT action FROM audit.audit_log
                        WHERE resource_id = :p OR resource_id = :i"""),
                {"p": pid, "i": iv.json()["id"]},
            ).scalars()
        )
    assert {
        "INTERVENTION_CREATED",
        "INTERVENTION_START",
        "INTERVENTION_PHOTO_ADDED",
        "INTERVENTION_COMPLETE",
        "CLEANUP_APPROVED",
    } <= actions
