"""Tareas administrativas por línea de comandos (no expuestas por HTTP, API_DESIGN §3.6).

python -m ecovision.bootstrap.cli import-medellin-territories
python -m ecovision.bootstrap.cli set-reporting NEIGHBORHOOD 0504 --enable
python -m ecovision.bootstrap.cli create-admin --email admin@example.org
python -m ecovision.bootstrap.cli reset-mfa --email admin@example.org
python -m ecovision.bootstrap.cli init-storage
python -m ecovision.bootstrap.cli upload-basemap medellin.pmtiles
"""

import argparse
import getpass
import sys
from pathlib import Path

from ecovision.modules.geospatial.application.use_cases import (
    ImportTerritories,
    SetReportingEnabled,
)
from ecovision.modules.geospatial.domain.model import TerritoryLevel
from ecovision.modules.geospatial.infrastructure.medellin_arcgis_feed import MedellinArcgisFeed
from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.modules.identity.application.use_cases import CreateStaffUser, ResetMfa
from ecovision.modules.identity.domain.model import Role, RoleAssignment
from ecovision.modules.identity.infrastructure.argon2_hasher import Argon2Hasher
from ecovision.modules.identity.infrastructure.postgres_repositories import (
    PostgresSessionRepository,
    PostgresStaffUserRepository,
)
from ecovision.shared.infrastructure.audit_sql import SqlAuditLog
from ecovision.shared.infrastructure.config import get_settings
from ecovision.shared.infrastructure.db import make_engine
from ecovision.shared.infrastructure.s3_storage import S3Storage
from ecovision.shared.kernel import DomainError, SystemClock

# Clave estable: el estilo del mapa en el frontend apunta siempre aquí (ADR-0014).
BASEMAP_KEY = "basemap/basemap.pmtiles"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ecovision")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("import-medellin-territories", help="Importa o actualiza los límites oficiales")
    reporting = sub.add_parser("set-reporting", help="Activa/desactiva la cobertura de reportes")
    reporting.add_argument("level", choices=[lvl.value for lvl in TerritoryLevel])
    reporting.add_argument("code")
    reporting.add_argument("--enable", action=argparse.BooleanOptionalAction, required=True)
    sub.add_parser("init-storage", help="Crea los buckets de almacenamiento si no existen")
    basemap = sub.add_parser("upload-basemap", help="Sube un recorte PMTiles del mapa base")
    basemap.add_argument("path", help="Archivo .pmtiles generado con `pmtiles extract`")
    admin = sub.add_parser("create-admin", help="Crea un administrador (pide la contraseña)")
    admin.add_argument("--email", required=True)
    admin.add_argument("--name")
    reset = sub.add_parser(
        "reset-mfa", help="Quita el TOTP de una cuenta (lo volverá a configurar)"
    )
    reset.add_argument("--email", required=True)
    args = parser.parse_args(argv)

    password = None
    if args.command == "create-admin":
        # Nunca por argumento: quedaría en el historial de la terminal.
        password = getpass.getpass("Contraseña (mínimo 12 caracteres): ")
        if password != getpass.getpass("Repite la contraseña: "):
            print("Las contraseñas no coinciden", file=sys.stderr)
            return 2

    settings = get_settings()
    if args.command in ("init-storage", "upload-basemap"):
        storage = S3Storage(
            settings.s3_endpoint_url,
            settings.s3_access_key.get_secret_value(),
            settings.s3_secret_key.get_secret_value(),
        )
        if args.command == "init-storage":
            for bucket in (
                settings.media_private_bucket,
                settings.media_public_bucket,
                settings.tiles_bucket,
            ):
                storage.ensure_bucket(bucket)
                print(f"Bucket listo: {bucket}")
            return 0
        content = Path(args.path).read_bytes()
        if not content.startswith(b"PMTiles\x03"):
            print("El archivo no es un PMTiles v3", file=sys.stderr)
            return 2
        storage.put(settings.tiles_bucket, BASEMAP_KEY, content, "application/vnd.pmtiles")
        print(f"Mapa base subido: {settings.tiles_bucket}/{BASEMAP_KEY} ({len(content)} bytes)")
        return 0

    engine = make_engine(settings.database_url.get_secret_value())
    try:
        with engine.begin() as conn:  # una sola transacción: todo o nada
            if args.command == "import-medellin-territories":
                report = ImportTerritories(
                    PostgisTerritoryRepository(conn), MedellinArcgisFeed(), SystemClock()
                ).execute()
                for level, counts in report.by_level.items():
                    print(f"{level}: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
            elif args.command == "set-reporting":
                n = SetReportingEnabled(PostgisTerritoryRepository(conn)).execute(
                    TerritoryLevel(args.level), args.code, args.enable
                )
                print(f"{n} territorio(s) actualizados: reporting_enabled={args.enable}")
            elif args.command == "reset-mfa":
                # Recuperación (teléfono perdido): solo quien opera el servidor. Queda auditado.
                ResetMfa(
                    PostgresStaffUserRepository(conn),
                    PostgresSessionRepository(conn),
                    SqlAuditLog(conn),
                    SystemClock(),
                ).execute(args.email)
                print("Segundo factor quitado: deberá configurarlo al entrar.")
            else:
                assert password is not None
                user_id = CreateStaffUser(
                    PostgresStaffUserRepository(conn),
                    Argon2Hasher(),
                    SqlAuditLog(conn),
                    SystemClock(),
                ).execute(args.email, password, args.name, RoleAssignment(Role.ADMIN))
                print(f"Administrador creado: {user_id}")
    except DomainError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
