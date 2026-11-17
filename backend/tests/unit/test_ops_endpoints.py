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
