"""Mapa, lista y ficha públicos por HTTP: mismos elementos para el mismo filtro, proyección de
estados (RN-31) y contrato de privacidad (solo ubicación aproximada, sin datos de personas)."""

import json
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from ecovision.bootstrap.api import create_app
from ecovision.modules.geospatial.domain.model import GeoPoint, snap_to_grid
from ecovision.shared.anti_abuse import PUBLIC_READ_PER_IP
from ecovision.shared.infrastructure.config import get_settings
from ecovision.shared.infrastructure.pseudonymize import pseudonymize
from tests.integration.test_moderation_api import (  # noqa: F401
    moderators,
    staff_client,
    territory_id,
)
from tests.integration.test_reports_api import INSIDE_A, post_report, territory  # noqa: F401

pytestmark = pytest.mark.integration
BBOX_A = "-30.0,-60.0,-29.9,-59.9"
# Nada de esto puede aparecer en una respuesta pública (contrato de privacidad, ROADMAP F4).
FORBIDDEN = ("reporter", "hash", "device", "description", "responsible", "email", "Rosa")


def test_public_reads_are_rate_limited_per_ip(app_engine: Engine) -> None:
    """API_DESIGN §5: 120 lecturas por IP por minuto en mapa, lista, fichas y consulta por
    código. Los envíos no cuentan: tienen sus propios límites."""
    salt = uuid4().hex
    citizen = TestClient(
        create_app(app_engine, get_settings().model_copy(update={"hash_salt": SecretStr(salt)}))
    )
    subject = pseudonymize("testclient", salt.encode())  # la IP que usa TestClient
    assert subject is not None
    key, rule = f"{PUBLIC_READ_PER_IP.scope}:{subject.hex()}", PUBLIC_READ_PER_IP
    start = rule.window_start(datetime.now(UTC))
    with app_engine.begin() as conn:  # contador ya en el tope, también en la ventana siguiente
        for window in (start, start + rule.window):
            conn.execute(
                text("""INSERT INTO shared.rate_limit_buckets (bucket_key, window_start, count)
                        VALUES (:k, :w, :n)"""),
                {"k": key, "w": window, "n": rule.limit},
            )
    try:
        for path in (
            "/api/v1/map/items",
            "/api/v1/community/needs-verification",
            "/api/v1/critical-points/PC-00000000",
            "/api/v1/reports/EV-00000000",
        ):
            r = citizen.get(path)
            assert r.status_code == 429, path
            assert r.json()["code"] == "RATE_LIMITED"
            assert 0 < int(r.headers["retry-after"]) <= 60
        sent = citizen.post(
            "/api/v1/reports/EV-00000000/validations",
            data={"kind": "STILL_PRESENT", "device_id": "device-reads"},
        )
        assert sent.status_code == 404  # llega al caso de uso: no lo frena el límite de lecturas
    finally:
        with app_engine.begin() as conn:
            conn.execute(
                text("DELETE FROM shared.rate_limit_buckets WHERE bucket_key = :k"), {"k": key}
            )


def codes(body: dict[str, object], key: str) -> set[str]:
    rows = body[key]
    assert isinstance(rows, list)
    return {r["properties"]["code"] if key == "features" else r["code"] for r in rows}


def test_public_map_list_and_place(
    app_engine: Engine,
    territory: str,  # noqa: F811
    moderators: dict[str, str],  # noqa: F811
) -> None:
    settings = get_settings().model_copy(update={"hash_salt": SecretStr(uuid4().hex)})
    citizen = TestClient(create_app(app_engine, settings))
    mod, csrf = staff_client(app_engine, moderators["commune"])
    submitted = [
        post_report(citizen, str(uuid4()), INSIDE_A, description="Lo dejó Rosa").json()
        for _ in range(4)
    ]
    accepted, pending, rejected, merged = (s["public_code"] for s in submitted)
    ids = {i["public_code"]: i["id"] for i in mod.get("/api/v1/admin/reports").json()["items"]}

    def decide(code: str, body: dict[str, object]) -> None:
        r = mod.post(
            f"/api/v1/admin/reports/{ids[code]}/decisions",
            json=body,
            headers={**csrf, "If-Match": '"1"'},
        )
        assert r.status_code == 200, r.text

    decide(accepted, {"decision": "ACCEPT", "point_mode": "NEW"})
    decide(rejected, {"decision": "REJECT", "reason": "SPAM"})
    decide(merged, {"decision": "MARK_DUPLICATE", "duplicate_of": ids[accepted]})
    point_code = citizen.get(f"/api/v1/reports/{accepted}").json()["critical_point_code"]
    assert point_code.startswith("PC-")

    # Mapa y lista: el pendiente (amarillo) y el lugar (rojo); ni rechazados, ni unidos, ni el
    # reporte aceptado como marcador propio (Q-1).
    features = citizen.get("/api/v1/map/features", params={"bbox": BBOX_A})
    assert features.headers["cache-control"] == "public, max-age=30"
    listing = citizen.get(
        "/api/v1/map/items", params={"territory_id": str(territory_id(app_engine, territory, "C1"))}
    )
    assert (
        codes(features.json(), "features")
        == codes(listing.json(), "items")
        == {
            pending,
            point_code,
        }
    )
    by_code = {i["code"]: i for i in listing.json()["items"]}
    assert by_code[pending]["status"]["code"] == "PENDING_VERIFICATION"
    assert (by_code[point_code]["status"]["color"], by_code[point_code]["category"]["code"]) == (
        "red",
        "ACCUMULATED_WASTE",
    )

    # Los filtros dan lo mismo en mapa y lista.
    for params, expected in (
        ({"status": "PENDING_VERIFICATION"}, {pending}),
        ({"status": "CONFIRMED"}, {point_code}),
        ({"category": "BULKY_WASTE"}, set()),
    ):
        on_map = citizen.get("/api/v1/map/features", params={"bbox": BBOX_A, **params}).json()
        on_list = citizen.get("/api/v1/map/items", params=params).json()
        assert codes(on_map, "features") == expected
        assert codes(on_list, "items") & {pending, point_code} == expected

    # El código del pendiente sale en el mapa: el mensaje del moderador solo lo ve quien reportó.
    url = f"/api/v1/admin/reports/{ids[pending]}"
    mod.post(f"{url}/review", headers={**csrf, "If-Match": '"1"'})
    ask = {"decision": "REQUEST_INFO", "message": "Toma la foto más cerca"}
    assert mod.post(f"{url}/decisions", json=ask, headers={**csrf, "If-Match": '"2"'}).is_success
    assert citizen.get(f"/api/v1/reports/{pending}").json()["info_request"] is None
    wrong = citizen.get(f"/api/v1/reports/{pending}", headers={"X-Reporter-Token": "x" * 43})
    assert wrong.json()["info_request"] is None
    mine = citizen.get(
        f"/api/v1/reports/{pending}",
        headers={"X-Reporter-Token": submitted[1]["reporter_token"]},
    )
    assert mine.json()["info_request"] == "Toma la foto más cerca"

    near = citizen.get("/api/v1/map/items", params={"near": "-59.95,-29.97"}).json()["items"]
    assert all(i["distance_m"] is not None for i in near if i["code"] in {pending, point_code})
    assert citizen.get("/api/v1/map/features", params={"bbox": "1,2"}).status_code == 422

    # Una limpieza en curso: el reporte aceptado y la ficha muestran "En limpieza".
    point_id = mod.get(f"/api/v1/admin/reports/{ids[accepted]}").json()["critical_point_id"]
    iv = mod.post(
        "/api/v1/admin/interventions",
        json={"critical_point_id": point_id, "responsible_name": "Doña Rosa"},
        headers=csrf,
    ).json()
    mod.post(f"/api/v1/admin/interventions/{iv['id']}/start", headers=csrf)
    assert citizen.get(f"/api/v1/reports/{accepted}").json()["status"]["label"] == "En limpieza"
    lookup_merged = citizen.get(f"/api/v1/reports/{merged}").json()
    # Unido: se indica el lugar, nunca el código de seguimiento de otra persona.
    assert (lookup_merged["status"]["code"], lookup_merged["merged_into"]) == ("MERGED", point_code)
    assert accepted not in json.dumps(lookup_merged)

    place = citizen.get(f"/api/v1/critical-points/{point_code.lower()}")
    assert place.status_code == 200, place.text
    body = place.json()
    assert (body["reports_count"], body["recurrence_count"], body["photos"]) == (1, 0, [])
    assert [h["label"] for h in body["history"]] == ["Problema confirmado", "En limpieza"]
    assert body["interventions"] == [
        {
            "status": "En curso",
            "started_at": body["interventions"][0]["started_at"],
            "completed_at": None,
            "organization": None,  # el responsable era una persona: no se publica su nombre
            "photos_before": [],
            "photos_after": [],
        }
    ]
    assert citizen.get("/api/v1/critical-points/PC-00000000").status_code == 404

    # Contrato de privacidad: solo la celda aproximada y ningún dato de personas.
    snapped = snap_to_grid(GeoPoint(-59.95, -29.97), settings.public_location_cell_m)
    on_map = citizen.get("/api/v1/map/features", params={"bbox": BBOX_A}).json()
    for f in on_map["features"]:
        assert f["geometry"]["coordinates"] == [snapped.lon, snapped.lat]
    assert body["public_location"] == {"lat": snapped.lat, "lon": snapped.lon}
    for payload in (on_map, listing.json(), body):
        text = json.dumps(payload)
        assert not any(word in text for word in FORBIDDEN), text
