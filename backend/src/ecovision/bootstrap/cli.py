"""Tareas administrativas por línea de comandos (no expuestas por HTTP, API_DESIGN §3.6).

python -m ecovision.bootstrap.cli import-medellin-territories
python -m ecovision.bootstrap.cli set-reporting NEIGHBORHOOD 0504 --enable
"""

import argparse
import sys

from ecovision.modules.geospatial.application.use_cases import (
    ImportTerritories,
    SetReportingEnabled,
)
from ecovision.modules.geospatial.domain.model import TerritoryLevel
from ecovision.modules.geospatial.infrastructure.medellin_arcgis_feed import MedellinArcgisFeed
from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.shared.infrastructure.config import get_settings
from ecovision.shared.infrastructure.db import make_engine
from ecovision.shared.kernel import SystemClock


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ecovision")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("import-medellin-territories", help="Importa o actualiza los límites oficiales")
    reporting = sub.add_parser("set-reporting", help="Activa/desactiva la cobertura de reportes")
    reporting.add_argument("level", choices=[lvl.value for lvl in TerritoryLevel])
    reporting.add_argument("code")
    reporting.add_argument("--enable", action=argparse.BooleanOptionalAction, required=True)
    args = parser.parse_args(argv)

    engine = make_engine(get_settings().database_url.get_secret_value())
    with engine.begin() as conn:  # una sola transacción: todo o nada
        repository = PostgisTerritoryRepository(conn)
        if args.command == "import-medellin-territories":
            report = ImportTerritories(repository, MedellinArcgisFeed(), SystemClock()).execute()
            for level, counts in report.by_level.items():
                print(f"{level}: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
        else:
            n = SetReportingEnabled(repository).execute(
                TerritoryLevel(args.level), args.code, args.enable
            )
            print(f"{n} territorio(s) actualizados: reporting_enabled={args.enable}")
    engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
