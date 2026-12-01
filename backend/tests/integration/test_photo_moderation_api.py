"""Moderación de fotos de punta a punta (ADR-0011): nada se publica sin aprobación, los pendientes
nunca muestran fotos (RN-31), la versión pública se lee sin credenciales y rechazar la retira."""

import importlib.util
import urllib.error
import urllib.request
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from ecovision.bootstrap.api import create_app
from ecovision.shared.infrastructure.config import get_settings
from tests.integration.test_field_work_api import photo
from tests.integration.test_moderation_api import moderators, staff_client  # noqa: F401
from tests.integration.test_reports_api import INSIDE_A, post_report, territory  # noqa: F401

pytestmark = pytest.mark.integration


def backfill_sql() -> str:
    """El relleno de la migración 0015, tal cual (el módulo empieza por un número)."""
    path = Path(__file__).parents[2] / "migrations/versions/0015_backfill_blur_regions.py"
    spec = importlib.util.spec_from_file_location("m0015", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return str(module.BACKFILL)


def anonymous_get(path: str) -> int:
    """Lee como cualquier visitante, directo del almacenamiento (el proxy reenvía igual)."""
    url = f"{get_settings().s3_endpoint_url}{path}"
    try:
        with urllib.request.urlopen(url, timeout=10) as response:  # noqa: S310 - URL local
            assert response.headers["Content-Type"] == "image/webp"
            return int(response.status)
    except urllib.error.HTTPError as exc:
        exc.close()
        return exc.code


def test_photos_are_public_only_after_approval(
    app_engine: Engine,
    territory: str,  # noqa: F811
    moderators: dict[str, str],  # noqa: F811
) -> None:
    settings = get_settings().model_copy(update={"hash_salt": SecretStr(uuid4().hex)})
    citizen = TestClient(create_app(app_engine, settings))
    mod, csrf = staff_client(app_engine, moderators["commune"])
    accepted, pending = (
        post_report(citizen, str(uuid4()), INSIDE_A).json()["public_code"] for _ in range(2)
    )
    ids = {i["public_code"]: i["id"] for i in mod.get("/api/v1/admin/reports").json()["items"]}
    accept = mod.post(
        f"/api/v1/admin/reports/{ids[accepted]}/decisions",
        json={"decision": "ACCEPT", "point_mode": "NEW"},
        headers={**csrf, "If-Match": '"1"'},
    )
    assert accept.status_code == 200, accept.text
    detail = mod.get(f"/api/v1/admin/reports/{ids[accepted]}").json()
    media_id, point_id = detail["photos"][0]["id"], detail["critical_point_id"]
    pending_media = mod.get(f"/api/v1/admin/reports/{ids[pending]}").json()["photos"][0]["id"]

    def moderate(
        mid: str, decision: str, client: TestClient = mod, h: dict[str, str] = csrf
    ) -> int:
        url = f"/api/v1/admin/media/{mid}/moderation"
        return client.post(url, json={"decision": decision}, headers=h).status_code

    # Sin moderar: nada público.
    assert citizen.get(f"/api/v1/reports/{accepted}").json()["photos"] == []

    # Un moderador de otro barrio no puede moderar fotos de este.
    other, other_csrf = staff_client(app_engine, moderators["other"])
    assert moderate(media_id, "APPROVE", other, other_csrf) == 403

    # Aprobar: la consulta y la ficha la muestran y se lee sin credenciales.
    assert moderate(media_id, "APPROVE") == 200
    assert moderate(media_id, "APPROVE") == 409  # ya aprobada
    urls = citizen.get(f"/api/v1/reports/{accepted}").json()["photos"]
    assert len(urls) == 1 and urls[0].startswith(f"/{settings.media_public_bucket}/photos/")
    assert anonymous_get(urls[0]) == 200
    point_code = citizen.get(f"/api/v1/reports/{accepted}").json()["critical_point_code"]
    assert citizen.get(f"/api/v1/critical-points/{point_code}").json()["photos"] == urls

    # Volver a publicar con zonas borradas (rostro, placa) reemplaza la versión pública.
    url = f"/api/v1/admin/media/{media_id}/moderation"
    zone = {"x": 0.1, "y": 0.1, "w": 0.3, "h": 0.2}
    outside = {**zone, "x": 0.9}  # se sale de la foto
    bad = mod.post(url, json={"decision": "APPROVE", "blur_regions": [outside]}, headers=csrf)
    assert bad.status_code == 422 and bad.json()["code"] == "INVALID_BLUR_REGION"
    ok = mod.post(url, json={"decision": "APPROVE", "blur_regions": [zone]}, headers=csrf)
    assert ok.status_code == 200, ok.text
    new_urls = citizen.get(f"/api/v1/reports/{accepted}").json()["photos"]
    assert len(new_urls) == 1 and new_urls != urls and anonymous_get(new_urls[0]) == 200
    assert anonymous_get(urls[0]) in (403, 404)  # la versión sin borrar ya no existe
    urls = new_urls

    # Otra republicación con una zona nueva conserva la anterior (nunca destapa lo ya borrado).
    plate = {"x": 0.6, "y": 0.7, "w": 0.2, "h": 0.08}
    again = mod.post(url, json={"decision": "APPROVE", "blur_regions": [plate]}, headers=csrf)
    assert again.status_code == 200, again.text
    with app_engine.connect() as conn:
        applied = conn.execute(
            text("""SELECT blur_regions FROM media.media_objects
                    WHERE parent_id = :p AND kind = 'PUBLIC_DERIVATIVE'
                      AND visibility = 'PUBLIC'"""),
            {"p": media_id},
        ).scalar_one()
    assert applied == [[0.1, 0.1, 0.3, 0.2], [0.6, 0.7, 0.2, 0.08]]

    # Versión sin registro de zonas (anterior a 0014): falla cerrado hasta que el relleno de la
    # migración 0015 las recupera de la auditoría (última aprobación de la foto).
    with app_engine.begin() as conn:
        conn.execute(
            text("""UPDATE media.media_objects SET blur_regions = NULL
                    WHERE parent_id = :p AND kind = 'PUBLIC_DERIVATIVE'
                      AND visibility = 'PUBLIC'"""),
            {"p": media_id},
        )
    blocked = mod.post(url, json={"decision": "APPROVE", "blur_regions": [zone]}, headers=csrf)
    assert (blocked.status_code, blocked.json()["code"]) == (422, "INVALID_BLUR_REGION")
    with app_engine.begin() as conn:
        conn.execute(text(backfill_sql()))
        restored = conn.execute(
            text("""SELECT blur_regions FROM media.media_objects
                    WHERE parent_id = :p AND kind = 'PUBLIC_DERIVATIVE'
                      AND visibility = 'PUBLIC'"""),
            {"p": media_id},
        ).scalar_one()
    assert restored == [[0.1, 0.1, 0.3, 0.2], [0.6, 0.7, 0.2, 0.08]]
    urls = citizen.get(f"/api/v1/reports/{accepted}").json()["photos"]

    # RN-31: un pendiente nunca muestra fotos, aunque estén aprobadas.
    assert moderate(pending_media, "APPROVE") == 200
    assert citizen.get(f"/api/v1/reports/{pending}").json()["photos"] == []

    # Fotos de la intervención aprobadas: la ficha muestra el antes y el después.
    iv = mod.post(
        "/api/v1/admin/interventions",
        json={"critical_point_id": point_id, "responsible_name": "JAC"},
        headers=csrf,
    ).json()
    after = mod.post(
        f"/api/v1/admin/interventions/{iv['id']}/media",
        headers=csrf,
        **photo("AFTER"),  # type: ignore[arg-type]
    ).json()["id"]
    place = citizen.get(f"/api/v1/critical-points/{point_code}").json()
    assert place["interventions"][0]["photos_after"] == []
    assert moderate(after, "APPROVE") == 200
    place = citizen.get(f"/api/v1/critical-points/{point_code}").json()
    assert len(place["interventions"][0]["photos_after"]) == 1

    # Rechazar una aprobada la retira de las respuestas y del almacenamiento público.
    assert moderate(media_id, "REJECT") == 200
    assert citizen.get(f"/api/v1/reports/{accepted}").json()["photos"] == []
    assert anonymous_get(urls[0]) in (403, 404)
    assert moderate(media_id, "APPROVE") == 409  # rechazada es definitiva
    assert moderate(str(uuid4()), "APPROVE") == 404
