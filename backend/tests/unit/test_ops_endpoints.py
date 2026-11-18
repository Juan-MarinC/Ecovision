from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine

from ecovision.bootstrap.api import create_app
from ecovision.shared.infrastructure.config import Settings

UNREACHABLE = "postgresql+psycopg://nobody:nopass@127.0.0.1:1/none"


def _client_with_unreachable_db() -> TestClient:
    # Puerto sin servicio: la base de datos no está disponible.
    engine = create_engine(UNREACHABLE, connect_args={"connect_timeout": 1})
    return TestClient(create_app(engine, Settings(database_url=SecretStr(UNREACHABLE))))


def test_health_responds_without_dependencies() -> None:
    response = _client_with_unreachable_db().get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_503_when_database_is_down() -> None:
    response = _client_with_unreachable_db().get("/ready")
    assert response.status_code == 503
    assert response.json()["checks"]["database"] == "down"


def test_invalid_coordinates_return_problem_json_before_touching_the_database() -> None:
    response = _client_with_unreachable_db().get("/api/v1/territories/locate?lat=95&lon=-75")
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["errors"][0]["field"] == "lat"


def test_every_response_carries_a_safe_request_id() -> None:
    client = _client_with_unreachable_db()
    generated = client.get("/health").headers["x-request-id"]
    assert len(generated) == 32
    assert (
        client.get("/health", headers={"X-Request-Id": "abc-123"}).headers["x-request-id"]
        == "abc-123"
    )
    injected = client.get("/health", headers={"X-Request-Id": "x\nFAKE LOG LINE"})
    assert injected.headers["x-request-id"] != "x\nFAKE LOG LINE"  # se reemplaza


def test_media_errors_map_to_http_status() -> None:
    from fastapi import FastAPI

    from ecovision.bootstrap.errors import install_error_handlers
    from ecovision.shared.media import ImageTooLarge, UnsupportedImageType

    app = FastAPI()
    install_error_handlers(app)

    @app.get("/type")
    def bad_type() -> None:
        raise UnsupportedImageType("no es imagen")

    @app.get("/size")
    def too_big() -> None:
        raise ImageTooLarge("grande")

    client = TestClient(app)
    assert client.get("/type").status_code == 415
    assert client.get("/size").status_code == 413
