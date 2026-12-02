"""detection de punta a punta en el backend (F5a, modo sombra): evento al subir una foto, cliente
HTTP contra un ai-engine simulado que descarga la URL prefirmada de verdad, y la sugerencia en la
ficha del moderador. El motor real tiene sus propios tests en ai-engine/tests."""

import json
import threading
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.request import urlopen
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from ecovision.bootstrap.api import create_app
from ecovision.bootstrap.detection import CITIZEN_PHOTO_STORED, analyze_photo_handler
from ecovision.bootstrap.reports import PrivatePhotoStore
from ecovision.modules.detection.domain.model import AnalysisResult, Detection, EngineUnavailable
from ecovision.modules.detection.infrastructure.http_analyzer import HttpImageAnalyzer
from ecovision.modules.detection.infrastructure.postgres import SqlAnalysisRepository
from ecovision.shared.infrastructure.config import get_settings
from ecovision.shared.infrastructure.s3_storage import S3Storage
from ecovision.shared.kernel import SystemClock
from ecovision.shared.outbox import OutboxEvent
from tests.integration.test_moderation_api import moderators, staff_client  # noqa: F401
from tests.integration.test_reports_api import INSIDE_A, post_report, territory  # noqa: F401
from tests.unit.test_image_sanitizer import jpeg_with_gps_and_orientation

pytestmark = pytest.mark.integration
TOKEN = "token-de-prueba-123456"  # noqa: S105 - token sintético de test


def storage() -> S3Storage:
    s = get_settings()
    return S3Storage(
        s.s3_endpoint_url, s.s3_access_key.get_secret_value(), s.s3_secret_key.get_secret_value()
    )


@pytest.fixture
def engine_stub() -> Iterator[dict[str, Any]]:
    """ai-engine simulado: exige el token, descarga la URL prefirmada y responde el contrato."""
    state: dict[str, Any] = {"calls": 0, "status": 200}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802 - nombre impuesto por http.server
            state["calls"] += 1
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert self.headers["Authorization"] == f"Bearer {TOKEN}"
            with urlopen(body["image_url"], timeout=5) as photo:  # noqa: S310 - test local
                state["fetched"] = photo.read(4)
            reply = {
                "analysis_id": body["analysis_id"],
                "model": {"name": "simulado", "version": "9", "dataset_version": "d1"},
                "quality": {"blur_score": 812.0, "acceptable": True, "issues": []},
                "detections": [
                    {"label": "garbage_bag", "confidence": 0.87, "bbox": [0.1, 0.2, 0.3, 0.4]}
                ],
                "summary": {"waste_likelihood": 0.91},
                "timings_ms": {"fetch": 1, "analysis": 1},
            }
            payload = json.dumps(reply).encode()
            self.send_response(state["status"])
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state["url"] = f"http://127.0.0.1:{server.server_address[1]}"
    yield state
    server.shutdown()


def test_citizen_photos_leave_an_analysis_event(
    app_engine: Engine,
    territory: str,  # noqa: F811
) -> None:
    """La foto del reporte deja el evento en la misma transacción; el envío no espera a la IA."""
    settings = get_settings().model_copy(update={"hash_salt": SecretStr(uuid4().hex)})
    citizen = TestClient(create_app(app_engine, settings))
    r = post_report(citizen, str(uuid4()), INSIDE_A)
    assert r.status_code == 201, r.text  # type: ignore[attr-defined]
    with app_engine.connect() as conn:
        media_id = conn.execute(
            text("""SELECT m.media_id FROM reports.report_media m
                    JOIN reports.reports r ON r.id = m.report_id WHERE r.public_code = :c"""),
            {"c": r.json()["public_code"]},  # type: ignore[attr-defined]
        ).scalar_one()
        events = conn.execute(
            text("SELECT count(*) FROM shared.outbox WHERE event_type = :t AND aggregate_id = :m"),
            {"t": CITIZEN_PHOTO_STORED, "m": media_id},
        ).scalar_one()
    assert events == 1


def test_handler_stores_the_engine_result_and_retries_when_it_is_down(
    app_engine: Engine, engine_stub: dict[str, Any]
) -> None:
    s3, settings = storage(), get_settings()
    with app_engine.begin() as conn:  # sin evento (analyze=False): el worker de Docker no la toca
        media_id = PrivatePhotoStore(conn, s3, settings.media_private_bucket, SystemClock()).store(
            jpeg_with_gps_and_orientation()
        )
    event = OutboxEvent(
        CITIZEN_PHOTO_STORED, "media", media_id, {"media_id": str(media_id)}, datetime.now(UTC)
    )
    try:
        down = analyze_photo_handler(
            app_engine, s3, HttpImageAnalyzer("http://127.0.0.1:9", TOKEN, 2), SystemClock()
        )
        with pytest.raises(EngineUnavailable):  # el outbox lo reintentará con espera
            down(event)

        handle = analyze_photo_handler(
            app_engine, s3, HttpImageAnalyzer(engine_stub["url"], TOKEN), SystemClock()
        )
        handle(event)
        handle(event)  # entrega repetida
        assert engine_stub["calls"] == 1
        assert engine_stub["fetched"][:2] == b"\xff\xd8"  # la URL prefirmada sirvió el JPEG
        with app_engine.connect() as conn:
            stored = SqlAnalysisRepository(conn).latest_for([media_id])[media_id]
        assert stored["status"] == "COMPLETED" and stored["model"] == "simulado 9"
        assert stored["quality"]["blur_score"] == 812.0
        assert stored["detections"] == [
            {"label": "garbage_bag", "confidence": 0.87, "bbox": [0.1, 0.2, 0.3, 0.4]}
        ]
    finally:
        with app_engine.begin() as conn:  # el análisis se borra en cascada con la foto
            key = conn.execute(
                text("DELETE FROM media.media_objects WHERE id = :m RETURNING object_key"),
                {"m": media_id},
            ).scalar_one()
        s3.delete(settings.media_private_bucket, key)


def test_moderator_sees_the_automatic_hint_per_photo(
    app_engine: Engine,
    territory: str,  # noqa: F811
    moderators: dict[str, str],  # noqa: F811
) -> None:
    settings = get_settings().model_copy(update={"hash_salt": SecretStr(uuid4().hex)})
    citizen = TestClient(create_app(app_engine, settings))
    code = post_report(citizen, str(uuid4()), INSIDE_A).json()["public_code"]  # type: ignore[attr-defined]
    mod, _ = staff_client(app_engine, moderators["commune"])
    report_id = next(
        i["id"]
        for i in mod.get("/api/v1/admin/reports").json()["items"]
        if i["public_code"] == code
    )
    detail = mod.get(f"/api/v1/admin/reports/{report_id}").json()
    media_id = UUID(detail["photos"][0]["id"])
    result = AnalysisResult(
        "simulado",
        "9",
        None,
        {"acceptable": False, "issues": ["BLURRY"]},
        (Detection("garbage_bag", 0.5, (0.1, 0.1, 0.2, 0.2)),),
        None,
    )
    with app_engine.begin() as conn:  # en el futuro: gana a cualquier análisis del worker local
        SqlAnalysisRepository(conn).add_completed(
            uuid4(), media_id, result, datetime.now(UTC) + timedelta(days=1)
        )
    hint = mod.get(f"/api/v1/admin/reports/{report_id}").json()["photos"][0]["analysis"]
    assert hint["status"] == "COMPLETED" and hint["model"] == "simulado 9"
    assert hint["quality"]["issues"] == ["BLURRY"]
    assert hint["detections"][0]["label"] == "garbage_bag"
    # Lo público nunca lleva la sugerencia (modo sombra).
    assert "analysis" not in json.dumps(citizen.get(f"/api/v1/reports/{code}").json())
