"""Reporte ciudadano de punta a punta por HTTP: territorio sintético con cobertura activa,
foto real sintética (SeaweedFS), PostGIS y respuestas públicas sin datos privados."""

from collections.abc import Iterator
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Connection, Engine, create_engine, text

from ecovision.bootstrap.api import create_app
from ecovision.modules.geospatial.domain.model import TerritoryLevel
from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.shared.infrastructure.config import get_settings
from tests.integration.test_geospatial_postgis import Clock, Feed, run_import, synthetic_features
from tests.unit.test_image_sanitizer import jpeg_with_gps_and_orientation

pytestmark = pytest.mark.integration
INSIDE_A = {"lat": "-59.95", "lon": "-29.97"}  # barrio sintético "A" (cobertura activa)
INSIDE_B = {"lat": "-59.95", "lon": "-29.92"}  # barrio sintético "B" (sin cobertura)


def migrator_engine() -> Engine:
    """La limpieza usa el rol migrador: la app no puede borrar historiales (append-only, RN-14)."""
    url = get_settings().migrator_database_url
    assert url is not None
    return create_engine(url.get_secret_value())


def _ids(conn: Connection, sql: str, **params: object) -> list[UUID]:
    return list(conn.execute(text(sql), params).scalars())


def purge_territory_data(name: str) -> None:
    """Borra reportes, puntos críticos, intervenciones y verificaciones del territorio sintético.
    Idempotente: se llama antes de borrar usuarios (FK de autoría) y del territorio."""
    admin = migrator_engine()
    with admin.begin() as conn:
        reports = _ids(
            conn,
            """SELECT r.id FROM reports.reports r
               JOIN geo.territories t ON t.id = r.territory_id
               JOIN geo.data_sources s ON s.id = t.source_id WHERE s.name = :n""",
            n=name,
        )
        points = _ids(
            conn,
            """SELECT p.id FROM monitoring.critical_points p
               JOIN geo.territories t ON t.id = p.territory_id
               JOIN geo.data_sources s ON s.id = t.source_id WHERE s.name = :n""",
            n=name,
        )
        interventions = _ids(
            conn,
            "SELECT id FROM interventions.interventions WHERE critical_point_id = ANY(:ids)",
            ids=points,
        )
        media = _ids(
            conn,
            "SELECT media_id FROM reports.report_media WHERE report_id = ANY(:ids)",
            ids=reports,
        ) + _ids(
            conn,
            "SELECT media_id FROM interventions.intervention_media"
            " WHERE intervention_id = ANY(:ids)",
            ids=interventions,
        )
        media += _ids(
            conn,
            "SELECT media_id FROM validation.validations WHERE media_id IS NOT NULL"
            " AND (report_id = ANY(:ids) OR critical_point_id = ANY(:ids))",
            ids=reports + points,
        )
        for sql, ids in (
            (
                "DELETE FROM shared.idempotency_keys WHERE resource_id IN (SELECT id FROM"
                " validation.validations"
                " WHERE report_id = ANY(:ids) OR critical_point_id = ANY(:ids))",
                reports + points,
            ),
            (
                "DELETE FROM validation.validations"
                " WHERE report_id = ANY(:ids) OR critical_point_id = ANY(:ids)",
                reports + points,
            ),
            ("DELETE FROM reports.report_status_history WHERE report_id = ANY(:ids)", reports),
            ("DELETE FROM reports.report_media WHERE report_id = ANY(:ids)", reports),
            ("DELETE FROM shared.idempotency_keys WHERE resource_id = ANY(:ids)", reports),
            ("DELETE FROM reports.reports WHERE id = ANY(:ids)", reports),
            (
                "DELETE FROM monitoring.cleanup_verifications WHERE critical_point_id = ANY(:ids)",
                points,
            ),
            (
                "DELETE FROM interventions.intervention_status_history"
                " WHERE intervention_id = ANY(:ids)",
                interventions,
            ),
            (
                "DELETE FROM interventions.intervention_media WHERE intervention_id = ANY(:ids)",
                interventions,
            ),
            ("DELETE FROM interventions.interventions WHERE id = ANY(:ids)", interventions),
            # Primero las versiones públicas (parent_id), luego los originales.
            ("DELETE FROM media.media_objects WHERE parent_id = ANY(:ids)", media),
            ("DELETE FROM media.media_objects WHERE id = ANY(:ids)", media),
            (
                "DELETE FROM monitoring.critical_point_status_history"
                " WHERE critical_point_id = ANY(:ids)",
                points,
            ),
            ("DELETE FROM monitoring.critical_points WHERE id = ANY(:ids)", points),
        ):
            conn.execute(text(sql), {"ids": ids})
    admin.dispose()


@pytest.fixture
def territory(app_engine: Engine) -> Iterator[str]:
    """Territorio sintético en el Atlántico sur; solo el barrio A recibe reportes."""
    name = f"test-reports-{uuid4()}"
    run_import(app_engine, Feed(name, synthetic_features()), Clock())
    with app_engine.begin() as conn:
        conn.execute(
            text("""UPDATE geo.territories SET reporting_enabled = true
                             WHERE official_code = 'A' AND valid_to IS NULL AND source_id =
                               (SELECT id FROM geo.data_sources WHERE name = :n)"""),
            {"n": name},
        )
    yield name
    purge_territory_data(name)
    with migrator_engine().begin() as conn:
        conn.execute(
            text(
                "DELETE FROM geo.territories WHERE source_id IN"
                " (SELECT id FROM geo.data_sources WHERE name = :n)"
            ),
            {"n": name},
        )
        conn.execute(text("DELETE FROM geo.data_sources WHERE name = :n"), {"n": name})


@pytest.fixture
def client(app_engine: Engine) -> TestClient:
    settings = get_settings().model_copy(update={"hash_salt": SecretStr(uuid4().hex)})
    return TestClient(create_app(app_engine, settings))


def post_report(client: TestClient, key: str, coords: dict[str, str], **form: str) -> object:
    data = {"category_code": "ACCUMULATED_WASTE", "location_source": "GPS", **coords, **form}
    return client.post(
        "/api/v1/reports",
        data=data,
        headers={"Idempotency-Key": key},
        files={"photo": ("foto.jpg", jpeg_with_gps_and_orientation(), "image/jpeg")},
    )


def test_categories_expose_special_warnings(client: TestClient) -> None:
    cats = {c["code"]: c for c in client.get("/api/v1/categories").json()}
    assert list(cats) == [
        "ACCUMULATED_WASTE",
        "CONSTRUCTION_DEBRIS",
        "BULKY_WASTE",
        "SPECIAL_HAZARDOUS",
        "OTHER_WASTE",
    ]
    special = cats["SPECIAL_HAZARDOUS"]
    assert special["handling"] == "SPECIAL" and "123" in special["emergency_notice"]
    assert "UNKNOWN" in special["subtypes"] and cats["OTHER_WASTE"]["subtypes"] is None


def test_submit_and_lookup_without_leaking_private_data(
    client: TestClient, territory: str, app_engine: Engine
) -> None:
    key = str(uuid4())
    r = post_report(client, key, INSIDE_A, description="Bolsas junto al poste")
    assert r.status_code == 201, r.text  # type: ignore[attr-defined]
    body = r.json()  # type: ignore[attr-defined]
    code, token = body["public_code"], body["reporter_token"]
    assert body["status"]["code"] == "PENDING_VERIFICATION"
    assert body["territory"]["neighborhood"] == "Sintético A"

    with app_engine.connect() as conn:
        row = conn.execute(
            text("""
            SELECT r.status, ST_Equals(r.location, r.public_location) AS same_point,
                   ST_Distance(r.location::geography, r.public_location::geography) AS dist_m,
                   r.reporter_token_hash, m.visibility, m.moderation_status,
                   (SELECT count(*) FROM reports.report_status_history h
                     WHERE h.report_id = r.id) AS history
            FROM reports.reports r
            JOIN reports.report_media rm ON rm.report_id = r.id AND rm.role = 'PRIMARY'
            JOIN media.media_objects m ON m.id = rm.media_id
            WHERE r.public_code = :c"""),
            {"c": code},
        ).one()
    assert row.status == "RECEIVED" and row.history == 1
    assert not row.same_point and row.dist_m <= 36  # aproximada a una celda de 50 m
    assert token.encode() not in bytes(row.reporter_token_hash)  # solo el hash
    assert (row.visibility, row.moderation_status) == ("PRIVATE", "PENDING")

    public = client.get(f"/api/v1/reports/{code.lower().replace('-', ' ')}")
    assert public.status_code == 200
    pub = public.json()
    assert pub["photos"] == []  # sin moderar no hay fotos públicas (ADR-0011)
    assert pub["history"][0]["label"] == "Recibido"
    shown = (pub["public_location"]["lat"], pub["public_location"]["lon"])
    assert shown != (-59.95, -29.97) and "location" not in {*pub} - {"public_location"}
    assert "reporter_token" not in public.text and "device" not in public.text


def test_idempotent_retry_and_conflict(client: TestClient, territory: str) -> None:
    key = str(uuid4())
    first = post_report(client, key, INSIDE_A).json()  # type: ignore[attr-defined]
    again = post_report(client, key, INSIDE_A).json()  # type: ignore[attr-defined]
    assert (again["public_code"], again["reporter_token"]) == (
        first["public_code"],
        first["reporter_token"],
    )
    conflict = post_report(client, key, INSIDE_A, description="otra cosa")
    assert conflict.status_code == 409  # type: ignore[attr-defined]


def test_coverage_and_file_validation(client: TestClient, territory: str) -> None:
    outside = post_report(client, str(uuid4()), INSIDE_B)
    assert outside.status_code == 422  # type: ignore[attr-defined]
    assert outside.json()["code"] == "OUT_OF_COVERAGE"  # type: ignore[attr-defined]

    not_image = client.post(
        "/api/v1/reports",
        data={"category_code": "ACCUMULATED_WASTE", "location_source": "GPS", **INSIDE_A},
        headers={"Idempotency-Key": str(uuid4())},
        files={"photo": ("x.jpg", b"<html>no soy una foto</html>", "image/jpeg")},
    )
    assert not_image.status_code == 415

    no_key = client.post("/api/v1/reports", data={"category_code": "ACCUMULATED_WASTE"})
    assert no_key.status_code == 422


def test_reporter_adds_photo_only_with_token(client: TestClient, territory: str) -> None:
    body = post_report(client, str(uuid4()), INSIDE_A).json()  # type: ignore[attr-defined]
    code, token = body["public_code"], body["reporter_token"]
    photo = {"photo": ("f.jpg", jpeg_with_gps_and_orientation(), "image/jpeg")}
    assert client.post(f"/api/v1/reports/{code}/photos", files=photo).status_code == 403
    ok = client.post(
        f"/api/v1/reports/{code}/photos", files=photo, headers={"X-Reporter-Token": token}
    )
    assert ok.status_code == 201
    assert client.get("/api/v1/reports/EV-ZZZZZZZZ").status_code == 404


def test_oversized_request_is_rejected_early(client: TestClient) -> None:
    r = client.post(
        "/api/v1/reports", content=b"x", headers={"Content-Length": str(13 * 1024 * 1024)}
    )
    assert r.status_code == 413


def test_coverage_enable_is_per_territory(app_engine: Engine, territory: str) -> None:
    with app_engine.connect() as conn:
        assert (
            PostgisTerritoryRepository(conn).set_reporting_enabled(
                TerritoryLevel.NEIGHBORHOOD, "NO-EXISTE", True
            )
            == 0
        )


def test_coverage_lists_only_territories_that_accept_reports(
    client: TestClient, territory: str
) -> None:
    names = {a["name"]: a for a in client.get("/api/v1/coverage").json()}
    assert "Sintético A" in names and "Sintético B" not in names
    min_lon, min_lat, max_lon, max_lat = names["Sintético A"]["bbox"]
    assert (min_lon, min_lat, max_lon, max_lat) == (-30.0, -60.0, -29.95, -59.9)
