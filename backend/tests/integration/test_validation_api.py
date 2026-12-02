"""Validaciones ciudadanas y "Ayudar a mi comunidad" por HTTP: RN-13 (no cambian el estado),
RN-15 (una por dispositivo, objetivo y tipo cada 24 h), RN-16 y RN-17, sin exponer autores."""

import json
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from ecovision.bootstrap.api import create_app
from ecovision.shared.infrastructure.config import get_settings
from tests.integration.test_moderation_api import (  # noqa: F401
    moderators,
    staff_client,
    territory_id,
)
from tests.integration.test_reports_api import INSIDE_A, post_report, territory  # noqa: F401
from tests.unit.test_image_sanitizer import jpeg_with_gps_and_orientation

pytestmark = pytest.mark.integration


def test_validations_and_community_list(
    app_engine: Engine,
    territory: str,  # noqa: F811
    moderators: dict[str, str],  # noqa: F811
) -> None:
    settings = get_settings().model_copy(update={"hash_salt": SecretStr(uuid4().hex)})
    citizen = TestClient(create_app(app_engine, settings))
    mod, csrf = staff_client(app_engine, moderators["commune"])
    pending, accepted, rejected = (
        post_report(citizen, str(uuid4()), INSIDE_A).json()["public_code"] for _ in range(3)
    )
    ids = {i["public_code"]: i["id"] for i in mod.get("/api/v1/admin/reports").json()["items"]}
    for code, body in (
        (accepted, {"decision": "ACCEPT", "point_mode": "NEW"}),
        (rejected, {"decision": "REJECT", "reason": "SPAM"}),
    ):
        r = mod.post(
            f"/api/v1/admin/reports/{ids[code]}/decisions",
            json=body,
            headers={**csrf, "If-Match": '"1"'},
        )
        assert r.status_code == 200, r.text
    point = citizen.get(f"/api/v1/reports/{accepted}").json()["critical_point_code"]

    def validate(path: str, kind: str, device: str = "device-aaaa", **files: object) -> object:
        return citizen.post(
            f"/api/v1/{path}/validations",
            data={"kind": kind, "device_id": device},
            files=files or None,  # type: ignore[arg-type]
        )

    c1 = str(territory_id(app_engine, territory, "C1"))

    def community() -> list[str]:
        r = citizen.get("/api/v1/community/needs-verification", params={"territory_id": c1})
        assert r.status_code == 200, r.text
        return [i["code"] for i in r.json()["items"]]

    # Sin aportes, ambos piden confirmación.
    assert set(community()) == {pending, point}

    # RN-15: uno por dispositivo, objetivo y tipo.
    first = validate(f"reports/{pending}", "STILL_PRESENT")
    assert first.status_code == 201 and "Gracias" in first.json()["message"]  # type: ignore[attr-defined]
    again = validate(f"reports/{pending}", "STILL_PRESENT")
    assert again.json()["code"] == "ALREADY_VALIDATED_RECENTLY"  # type: ignore[attr-defined]
    assert again.status_code == 429  # type: ignore[attr-defined]
    assert validate(f"reports/{pending}", "APPEARS_CLEAN").status_code == 201  # type: ignore[attr-defined]
    assert validate(f"reports/{pending}", "STILL_PRESENT", "device-bbbb").status_code == 201  # type: ignore[attr-defined]

    # RN-13: el reporte sigue pendiente; el resumen solo cuenta, sin autores.
    lookup = citizen.get(f"/api/v1/reports/{pending}").json()
    assert lookup["status"]["code"] == "PENDING_VERIFICATION"
    summary = lookup["validation_summary"]
    assert (summary["still_present"], summary["appears_clean"]) == (2, 1)
    assert "device" not in json.dumps(lookup)

    # Con un aporte reciente, el pendiente sale de la lista; el lugar sigue.
    assert community() == [point]

    # RN-17: la foto pasa por la tubería de media y queda pendiente de moderación.
    no_photo = validate(f"critical-points/{point}", "PHOTO_ONLY")
    assert no_photo.status_code == 422  # type: ignore[attr-defined]
    photo = ("foto.jpg", jpeg_with_gps_and_orientation(), "image/jpeg")
    with_photo = validate(f"critical-points/{point.lower()}", "PHOTO_ONLY", photo=photo)
    assert with_photo.status_code == 201, with_photo.text  # type: ignore[attr-defined]
    with app_engine.connect() as conn:
        status = conn.execute(
            text("""SELECT o.moderation_status, o.visibility FROM validation.validations v
                    JOIN media.media_objects o ON o.id = v.media_id WHERE v.id = :id"""),
            {"id": with_photo.json()["id"]},  # type: ignore[attr-defined]
        ).one()
    assert tuple(status) == ("PENDING", "PRIVATE")
    place = citizen.get(f"/api/v1/critical-points/{point}").json()
    assert place["status"]["code"] == "CONFIRMED" and place["photos"] == []
    assert place["validation_summary"]["last_at"] is not None
    assert community() == []

    # RN-16: lo rechazado o inexistente no se valida; el dispositivo es obligatorio.
    assert validate(f"reports/{rejected}", "STILL_PRESENT").status_code == 409  # type: ignore[attr-defined]
    assert validate("critical-points/PC-00000000", "STILL_PRESENT").status_code == 404  # type: ignore[attr-defined]
    missing = citizen.post(f"/api/v1/reports/{pending}/validations", data={"kind": "STILL_PRESENT"})
    assert missing.status_code == 422


def test_retry_with_same_idempotency_key_returns_the_same_contribution(
    app_engine: Engine,
    territory: str,  # noqa: F811
) -> None:
    """Si la respuesta se perdió, el reintento con la misma clave recibe el mismo aporte en vez
    del aviso de RN-15. La misma clave con otros datos es un conflicto."""
    settings = get_settings().model_copy(update={"hash_salt": SecretStr(uuid4().hex)})
    citizen = TestClient(create_app(app_engine, settings))
    code = post_report(citizen, str(uuid4()), INSIDE_A).json()["public_code"]
    key = str(uuid4())

    def send(kind: str, idempotency_key: str | None = key) -> object:
        return citizen.post(
            f"/api/v1/reports/{code}/validations",
            data={"kind": kind, "device_id": "device-retry"},
            headers={"Idempotency-Key": idempotency_key} if idempotency_key else None,
        )

    first, retry = send("STILL_PRESENT"), send("STILL_PRESENT")
    assert first.status_code == retry.status_code == 201, retry.text  # type: ignore[attr-defined]
    assert first.json()["id"] == retry.json()["id"]  # type: ignore[attr-defined]
    conflict = send("APPEARS_CLEAN")
    assert conflict.status_code == 409  # type: ignore[attr-defined]
    assert conflict.json()["code"] == "IDEMPOTENCY_CONFLICT"  # type: ignore[attr-defined]
    # Sin clave sigue valiendo RN-15, y el resumen cuenta un solo aporte.
    assert send("STILL_PRESENT", None).json()["code"] == "ALREADY_VALIDATED_RECENTLY"  # type: ignore[attr-defined]
    summary = citizen.get(f"/api/v1/reports/{code}").json()["validation_summary"]
    assert summary["still_present"] == 1


def test_same_device_and_target_are_serialized(app_engine: Engine) -> None:
    """RN-15 bajo carrera: mientras una transacción comprueba y guarda, otra del mismo
    dispositivo y objetivo espera (pg_advisory_xact_lock); otro objetivo no espera."""
    import threading

    from ecovision.modules.validation.infrastructure.postgres import (
        PostgresValidationRepository,
    )

    device, target = b"device", uuid4()
    finished: dict[str, bool] = {}

    def second(name: str, target_id: object) -> None:
        with app_engine.begin() as conn:
            PostgresValidationRepository(conn).lock_subject(device, target_id)  # type: ignore[arg-type]
            finished[name] = True

    with app_engine.begin() as conn:
        PostgresValidationRepository(conn).lock_subject(device, target)
        same = threading.Thread(target=second, args=("same", target))
        other = threading.Thread(target=second, args=("other", uuid4()))
        same.start()
        other.start()
        other.join(timeout=5)
        same.join(timeout=1)
        assert finished == {"other": True}  # el mismo objetivo sigue esperando
    same.join(timeout=5)
    assert finished == {"other": True, "same": True}
