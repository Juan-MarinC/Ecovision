from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from ecovision.bootstrap.api import create_app


def _client_with_unreachable_db() -> TestClient:
    # Puerto sin servicio: la base de datos no está disponible.
    engine = create_engine(
        "postgresql+psycopg://nobody:nopass@127.0.0.1:1/none", connect_args={"connect_timeout": 1}
    )
    return TestClient(create_app(engine))


def test_health_responds_without_dependencies() -> None:
    response = _client_with_unreachable_db().get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_503_when_database_is_down() -> None:
    response = _client_with_unreachable_db().get("/ready")
    assert response.status_code == 503
    assert response.json()["checks"]["database"] == "down"
