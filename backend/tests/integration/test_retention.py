"""Retención de seudónimos (PRIVACY_COMPLIANCE §3, puerta G4): el hash de IP dura 30 días y el
de dispositivo 90. Corre con el rol de la aplicación, el mismo que usa el worker."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from ecovision.bootstrap.api import create_app
from ecovision.bootstrap.retention import purge_pseudonyms
from ecovision.shared.infrastructure.config import get_settings
from tests.integration.test_moderation_api import moderators, staff_client  # noqa: F401
from tests.integration.test_reports_api import INSIDE_A, post_report, territory  # noqa: F401

pytestmark = pytest.mark.integration


def test_ip_and_device_hashes_expire(
    app_engine: Engine,
    territory: str,  # noqa: F811
    moderators: dict[str, str],  # noqa: F811
) -> None:
    settings = get_settings().model_copy(update={"hash_salt": SecretStr(uuid4().hex)})
    citizen = TestClient(create_app(app_engine, settings))
    code = post_report(citizen, str(uuid4()), INSIDE_A, device_id="device-retention").json()[
        "public_code"
    ]
    v = citizen.post(
        f"/api/v1/reports/{code}/validations",
        data={"kind": "STILL_PRESENT", "device_id": "device-retention"},
    )
    assert v.status_code == 201, v.text
    staff_client(app_engine, moderators["commune"])  # abre una sesión con hash de IP

    def hashes() -> dict[str, tuple[bool, ...]]:
        """True si el hash sigue guardado."""
        with app_engine.connect() as conn:
            return {
                "report": tuple(
                    conn.execute(
                        text("""SELECT ip_hash IS NOT NULL, device_hash IS NOT NULL
                                FROM reports.reports WHERE public_code = :c"""),
                        {"c": code},
                    ).one()
                ),
                "validation": tuple(
                    conn.execute(
                        text("""SELECT ip_hash IS NOT NULL, device_hash IS NOT NULL
                                FROM validation.validations WHERE id = :id"""),
                        {"id": v.json()["id"]},
                    ).one()
                ),
                "session": tuple(
                    conn.execute(
                        text("""SELECT bool_or(s.ip_hash IS NOT NULL) FROM identity.sessions s
                                JOIN identity.users u ON u.id = s.user_id WHERE u.email = :e"""),
                        {"e": moderators["commune"]},
                    ).one()
                ),
            }

    now = datetime.now(UTC)
    assert hashes() == {"report": (True, True), "validation": (True, True), "session": (True,)}
    early = purge_pseudonyms(app_engine, now + timedelta(days=29))
    assert hashes() == {"report": (True, True), "validation": (True, True), "session": (True,)}
    assert early["idempotency_keys"] >= 1  # la del reporte vence a las 24 h
    purge_pseudonyms(app_engine, now + timedelta(days=31))
    assert hashes() == {"report": (False, True), "validation": (False, True), "session": (False,)}
    purge_pseudonyms(app_engine, now + timedelta(days=91))
    assert hashes() == {"report": (False, False), "validation": (False, False), "session": (False,)}

    # El reporte y el aporte siguen: solo se borró el seudónimo.
    assert citizen.get(f"/api/v1/reports/{code}").json()["validation_summary"]["still_present"] == 1
