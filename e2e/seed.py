"""Datos sintéticos para el E2E del ciclo completo (T-4.9). Corre DENTRO del contenedor de la API,
que ya tiene el paquete y las credenciales:

    docker compose exec -T api python - seed < e2e/seed.py            -> JSON con los datos
    docker compose exec -T api python - cleanup <fuente> <correo> < e2e/seed.py

Crea un territorio sintético en el Atlántico sur (lejos de los datos oficiales de Medellín) con un
barrio que acepta reportes, y un MODERADOR de ese territorio con contraseña aleatoria. Nunca se usa
con datos reales; `cleanup` lo borra todo (también los objetos del almacenamiento)."""

import json
import secrets
import sys
from uuid import uuid4

from ecovision.modules.geospatial.application.use_cases import ImportTerritories
from ecovision.modules.geospatial.domain.model import DataSource, TerritoryFeature, TerritoryLevel
from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.modules.identity.application.use_cases import CreateStaffUser
from ecovision.modules.identity.domain.model import Role, RoleAssignment
from ecovision.modules.identity.infrastructure.argon2_hasher import Argon2Hasher
from ecovision.modules.identity.infrastructure.postgres_repositories import (
    PostgresStaffUserRepository,
)
from ecovision.shared.infrastructure.audit_sql import SqlAuditLog
from ecovision.shared.infrastructure.config import get_settings
from ecovision.shared.infrastructure.db import make_engine
from ecovision.shared.infrastructure.s3_storage import S3Storage
from ecovision.shared.kernel import SystemClock
from sqlalchemy import create_engine, text

POINT = {"lat": -59.95, "lon": -29.97}  # dentro del barrio sintético "A"


def box(lon0: float, lat0: float, lon1: float, lat1: float) -> dict[str, object]:
    ring = [[lon0, lat0], [lon1, lat0], [lon1, lat1], [lon0, lat1], [lon0, lat0]]
    return {"type": "Polygon", "coordinates": [ring]}


class Feed:
    def __init__(self, name: str) -> None:
        self.source = DataSource(name, "e2e", "https://example.invalid", None, False)
        L = TerritoryLevel
        self._features = [
            TerritoryFeature(
                L.MUNICIPALITY,
                "M1",
                None,
                "Municipio E2E",
                None,
                box(-30.0, -60.0, -29.9, -59.9),
                None,
                None,
            ),
            TerritoryFeature(
                L.COMMUNE,
                "C1",
                "M1",
                "Comuna E2E",
                None,
                box(-30.0, -60.0, -29.9, -59.9),
                None,
                None,
            ),
            TerritoryFeature(
                L.NEIGHBORHOOD,
                "A",
                "C1",
                "Barrio E2E",
                None,
                box(-30.0, -60.0, -29.95, -59.9),
                None,
                None,
            ),
        ]

    def fetch(self, level: TerritoryLevel) -> list[TerritoryFeature]:
        return [f for f in self._features if f.level is level]


def seed() -> None:
    settings = get_settings()
    engine = make_engine(settings.database_url.get_secret_value())
    source = f"e2e-{uuid4().hex[:12]}"
    email, password = f"e2e-{uuid4().hex[:8]}@example.org", secrets.token_urlsafe(24)
    with engine.begin() as conn:
        ImportTerritories(PostgisTerritoryRepository(conn), Feed(source), SystemClock()).execute()
        ids = dict(
            conn.execute(
                text("""SELECT t.official_code, t.id FROM geo.territories t
                        JOIN geo.data_sources s ON s.id = t.source_id
                        WHERE s.name = :n AND t.valid_to IS NULL"""),
                {"n": source},
            ).all()
        )
        conn.execute(
            text("UPDATE geo.territories SET reporting_enabled = true WHERE id = :id"),
            {"id": ids["A"]},
        )
        CreateStaffUser(
            PostgresStaffUserRepository(conn), Argon2Hasher(), SqlAuditLog(conn), SystemClock()
        ).execute(email, password, "E2E", RoleAssignment(Role.MODERATOR, territory_id=ids["C1"]))
    print(json.dumps({"source": source, "email": email, "password": password, **POINT}))


def cleanup(source: str, email: str) -> None:
    settings = get_settings()
    assert settings.migrator_database_url is not None
    # Rol migrador: los historiales son append-only para la app (RN-14).
    engine = create_engine(settings.migrator_database_url.get_secret_value())
    storage = S3Storage(
        settings.s3_endpoint_url,
        settings.s3_access_key.get_secret_value(),
        settings.s3_secret_key.get_secret_value(),
    )

    def ids(conn, sql: str, **p: object) -> list:  # type: ignore[no-untyped-def]
        return list(conn.execute(text(sql), p).scalars())

    with engine.begin() as conn:
        reports = ids(
            conn,
            """SELECT x.id FROM reports.reports x
               JOIN geo.territories t ON t.id = x.territory_id
               JOIN geo.data_sources s ON s.id = t.source_id WHERE s.name = :n""",
            n=source,
        )
        points = ids(
            conn,
            """SELECT x.id FROM monitoring.critical_points x
               JOIN geo.territories t ON t.id = x.territory_id
               JOIN geo.data_sources s ON s.id = t.source_id WHERE s.name = :n""",
            n=source,
        )
        ivs = ids(
            conn,
            "SELECT id FROM interventions.interventions WHERE critical_point_id = ANY(:i)",
            i=points,
        )
        media = (
            ids(
                conn,
                "SELECT media_id FROM reports.report_media WHERE report_id = ANY(:i)",
                i=reports,
            )
            + ids(
                conn,
                "SELECT media_id FROM interventions.intervention_media"
                " WHERE intervention_id = ANY(:i)",
                i=ivs,
            )
            + ids(
                conn,
                "SELECT media_id FROM validation.validations WHERE media_id IS NOT NULL"
                " AND (report_id = ANY(:i) OR critical_point_id = ANY(:j))",
                i=reports,
                j=points,
            )
        )
        objects = conn.execute(
            text(
                "SELECT bucket, object_key FROM media.media_objects"
                " WHERE id = ANY(:m) OR parent_id = ANY(:m)"
            ),
            {"m": media},
        ).all()
        for sql, p in (
            (
                "DELETE FROM validation.validations"
                " WHERE report_id = ANY(:i) OR critical_point_id = ANY(:j)",
                {"i": reports, "j": points},
            ),
            ("DELETE FROM reports.report_status_history WHERE report_id = ANY(:i)", {"i": reports}),
            ("DELETE FROM reports.report_media WHERE report_id = ANY(:i)", {"i": reports}),
            ("DELETE FROM shared.idempotency_keys WHERE resource_id = ANY(:i)", {"i": reports}),
            ("DELETE FROM reports.reports WHERE id = ANY(:i)", {"i": reports}),
            (
                "DELETE FROM monitoring.cleanup_verifications WHERE critical_point_id = ANY(:i)",
                {"i": points},
            ),
            (
                "DELETE FROM interventions.intervention_status_history"
                " WHERE intervention_id = ANY(:i)",
                {"i": ivs},
            ),
            (
                "DELETE FROM interventions.intervention_media WHERE intervention_id = ANY(:i)",
                {"i": ivs},
            ),
            ("DELETE FROM interventions.interventions WHERE id = ANY(:i)", {"i": ivs}),
            ("DELETE FROM media.media_objects WHERE parent_id = ANY(:i)", {"i": media}),
            ("DELETE FROM media.media_objects WHERE id = ANY(:i)", {"i": media}),
            (
                "DELETE FROM monitoring.critical_point_status_history"
                " WHERE critical_point_id = ANY(:i)",
                {"i": points},
            ),
            ("DELETE FROM monitoring.critical_points WHERE id = ANY(:i)", {"i": points}),
        ):
            conn.execute(text(sql), p)
        uid = conn.execute(
            text("SELECT id FROM identity.users WHERE email = :e"), {"e": email}
        ).scalar_one_or_none()
        if uid:
            for sql in (
                "DELETE FROM identity.sessions WHERE user_id = :u",
                "DELETE FROM identity.user_roles WHERE user_id = :u",
                "DELETE FROM identity.users WHERE id = :u",
            ):
                conn.execute(text(sql), {"u": uid})
        conn.execute(
            text(
                "DELETE FROM geo.territories"
                " WHERE source_id IN (SELECT id FROM geo.data_sources WHERE name = :n)"
            ),
            {"n": source},
        )
        conn.execute(text("DELETE FROM geo.data_sources WHERE name = :n"), {"n": source})
    for bucket, key in objects:
        storage.delete(bucket, key)
    print(json.dumps({"reports": len(reports), "points": len(points), "objects": len(objects)}))


if __name__ == "__main__":
    if sys.argv[1:2] == ["seed"]:
        seed()
    elif sys.argv[1:2] == ["cleanup"] and len(sys.argv) == 4 and sys.argv[2].startswith("e2e-"):
        cleanup(sys.argv[2], sys.argv[3])  # solo fuentes "e2e-…": nunca borra datos oficiales
    else:
        sys.exit("uso: seed | cleanup e2e-<fuente> <correo>")
