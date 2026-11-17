"""Composition root HTTP. Arranque: uvicorn ecovision.bootstrap.api:create_app --factory"""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import Engine

from ecovision.shared.infrastructure.config import get_settings
from ecovision.shared.infrastructure.db import database_is_ready, make_engine


def create_app(engine: Engine | None = None) -> FastAPI:
    if engine is None:
        engine = make_engine(get_settings().database_url.get_secret_value())

    app = FastAPI(title="EcoVision Medellín API", version="0.1.0")

    @app.get("/health", tags=["ops"])
    def health() -> dict[str, str]:
        """El proceso responde (liveness)."""
        return {"status": "ok"}

    @app.get("/ready", tags=["ops"])
    def ready() -> JSONResponse:
        """Las dependencias están disponibles (readiness)."""
        db_ok = database_is_ready(engine)
        return JSONResponse(
            status_code=200 if db_ok else 503,
            content={
                "status": "ok" if db_ok else "unavailable",
                "checks": {"database": "up" if db_ok else "down"},
            },
        )

    return app
