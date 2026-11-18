"""Composition root HTTP. Arranque: uvicorn ecovision.bootstrap.api:create_app --factory"""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import Engine

from ecovision.bootstrap.errors import install_error_handlers
from ecovision.bootstrap.identity import SqlIdentityGateway
from ecovision.modules.geospatial.api.router import build_router as geospatial_router
from ecovision.modules.geospatial.application.use_cases import LocatePoint
from ecovision.modules.geospatial.domain.model import TerritoryPath
from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.modules.identity.api.router import build_router as identity_router
from ecovision.modules.identity.infrastructure.argon2_hasher import Argon2Hasher
from ecovision.shared.anti_abuse import LOCATE_PER_IP, enforce
from ecovision.shared.infrastructure.config import Settings, get_settings
from ecovision.shared.infrastructure.db import database_is_ready, make_engine
from ecovision.shared.infrastructure.pseudonymize import pseudonymize
from ecovision.shared.infrastructure.rate_counter_sql import SqlRateCounter
from ecovision.shared.kernel import SystemClock


def create_app(engine: Engine | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    if engine is None:
        engine = make_engine(settings.database_url.get_secret_value())
    db = engine

    app = FastAPI(title="EcoVision Medellín API", version="0.1.0")
    install_error_handlers(app)

    @app.get("/health", tags=["ops"])
    def health() -> dict[str, str]:
        """El proceso responde (liveness)."""
        return {"status": "ok"}

    @app.get("/ready", tags=["ops"])
    def ready() -> JSONResponse:
        """Las dependencias están disponibles (readiness)."""
        db_ok = database_is_ready(db)
        return JSONResponse(
            status_code=200 if db_ok else 503,
            content={
                "status": "ok" if db_ok else "unavailable",
                "checks": {"database": "up" if db_ok else "down"},
            },
        )

    salt = settings.hash_salt.get_secret_value().encode()

    def locate(lat: float, lon: float, ip: str | None) -> TerritoryPath:
        subject = pseudonymize(ip, salt)
        # Sin IP conocida no se usa un contador compartido: bloquearía a todos los ciudadanos.
        if subject is not None:
            with db.begin() as conn:
                enforce(SqlRateCounter(conn), LOCATE_PER_IP, subject.hex(), SystemClock().now())
        with db.connect() as conn:
            use_case = LocatePoint(
                PostgisTerritoryRepository(conn), settings.territory_gap_tolerance_m
            )
            return use_case.execute(lat, lon)

    app.include_router(geospatial_router(locate))

    identity = SqlIdentityGateway(db, salt, Argon2Hasher())
    app.include_router(identity_router(identity, settings.session_cookie_secure))
    return app
