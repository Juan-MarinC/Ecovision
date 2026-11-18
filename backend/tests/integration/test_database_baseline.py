import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.exc import ProgrammingError

from ecovision.bootstrap.api import create_app
from ecovision.shared.kernel import new_id

pytestmark = pytest.mark.integration


def test_ready_is_ok_against_real_database(app_engine: Engine) -> None:
    response = TestClient(create_app(app_engine)).get("/ready")
    assert response.status_code == 200
    assert response.json()["checks"] == {"database": "up", "storage": "up"}


def test_app_role_can_append_to_audit_log(app_engine: Engine) -> None:
    with app_engine.connect() as conn:
        conn.execute(
            text("INSERT INTO audit.audit_log (actor_type, action) VALUES ('SYSTEM', 'test')")
        )
        conn.rollback()


@pytest.mark.parametrize(
    "statement",
    ["UPDATE audit.audit_log SET action = 'x'", "DELETE FROM audit.audit_log"],
)
def test_app_role_cannot_modify_audit_log(app_engine: Engine, statement: str) -> None:
    with app_engine.connect() as conn, pytest.raises(ProgrammingError, match="permission denied"):
        conn.execute(text(statement))


def test_app_role_cannot_create_tables(app_engine: Engine) -> None:
    with app_engine.connect() as conn, pytest.raises(ProgrammingError, match="permission denied"):
        conn.execute(text("CREATE TABLE shared.intruder (id int)"))


def test_outbox_rejects_duplicate_event_ids(app_engine: Engine) -> None:
    event_id = new_id()
    insert = text(
        "INSERT INTO shared.outbox (event_id, event_type, aggregate_type, aggregate_id, payload,"
        " occurred_at) VALUES (:e, 'TestEvent', 'Test', :a, CAST(:p AS jsonb), now())"
    )
    params = {"e": event_id, "a": new_id(), "p": json.dumps({"k": 1})}
    with app_engine.connect() as conn:
        conn.execute(insert, params)
        with pytest.raises(Exception, match="duplicate key"):
            conn.execute(insert, params)
        conn.rollback()
