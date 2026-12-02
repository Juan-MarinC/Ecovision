"""Composition root HTTP. Arranque: uvicorn ecovision.bootstrap.api:create_app --factory"""

import re
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import Engine

from ecovision.bootstrap.analytics import SqlAnalyticsGateway
from ecovision.bootstrap.community import SqlValidationGateway
from ecovision.bootstrap.errors import install_error_handlers
from ecovision.bootstrap.field_work import SqlFieldWorkGateway
from ecovision.bootstrap.identity import SqlIdentityGateway, SqlStaffGateway
from ecovision.bootstrap.media import SqlMediaModerationGateway
from ecovision.bootstrap.media import build_router as media_router
from ecovision.bootstrap.moderation import SqlModerationGateway
from ecovision.bootstrap.public_map import PublicMap
from ecovision.bootstrap.public_map import build_router as public_map_router
from ecovision.bootstrap.reports import SqlReportsGateway
from ecovision.modules.analytics.api.router import build_router as analytics_router
from ecovision.modules.geospatial.api.router import build_router as geospatial_router
from ecovision.modules.geospatial.application.use_cases import LocatePoint
from ecovision.modules.geospatial.domain.model import CoverageArea, TerritoryPath
from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.modules.identity.api.router import build_router as identity_router
from ecovision.modules.identity.api.router import session_dependency
from ecovision.modules.identity.api.staff_router import build_router as staff_router
from ecovision.modules.identity.infrastructure.aes_cipher import AesGcmCipher
from ecovision.modules.identity.infrastructure.argon2_hasher import Argon2Hasher
from ecovision.modules.interventions.api.admin_router import (
    build_admin_router as interventions_admin_router,
)
from ecovision.modules.monitoring.api.admin_router import (
    build_admin_router as critical_points_admin_router,
)
from ecovision.modules.reports.api.admin_router import build_admin_router
from ecovision.modules.reports.api.router import build_router as reports_router
from ecovision.modules.validation.api.router import build_router as validation_router
from ecovision.shared.anti_abuse import LOCATE_PER_IP, PUBLIC_READ_PER_IP, RateRule, enforce
from ecovision.shared.infrastructure.config import Settings, get_settings
from ecovision.shared.infrastructure.db import database_is_ready, make_engine
from ecovision.shared.infrastructure.observability import request_id_var
from ecovision.shared.infrastructure.pseudonymize import pseudonymize
from ecovision.shared.infrastructure.rate_counter_sql import SqlRateCounter
from ecovision.shared.infrastructure.s3_storage import S3Storage
from ecovision.shared.kernel import SystemClock

# Se acepta el X-Request-Id del cliente solo si es inocuo (evita inyección en los logs).
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")
MAX_REQUEST_BYTES = 12 * 1024 * 1024


def create_app(engine: Engine | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    if engine is None:
        engine = make_engine(settings.database_url.get_secret_value())
    db = engine

    app = FastAPI(title="EcoVision Medellín API", version="0.1.0")
    install_error_handlers(app)
    storage = S3Storage(
        settings.s3_endpoint_url,
        settings.s3_access_key.get_secret_value(),
        settings.s3_secret_key.get_secret_value(),
    )

    @app.middleware("http")
    async def request_id(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # Tope temprano por Content-Length (fotos de hasta 10 MB más el formulario).
        # shortcut: no cubre cuerpos sin Content-Length; el proxy (F3) debe limitar también.
        declared = request.headers.get("content-length", "")
        if declared.isdigit() and int(declared) > MAX_REQUEST_BYTES:
            return JSONResponse(
                {
                    "type": "about:blank",
                    "title": "La foto es demasiado grande",
                    "status": 413,
                    "code": "FILE_TOO_LARGE",
                    "detail": "El envío supera el tamaño permitido",
                },
                status_code=413,
                media_type="application/problem+json",
            )
        incoming = request.headers.get("x-request-id", "")
        rid = incoming if _SAFE_REQUEST_ID.match(incoming) else uuid.uuid4().hex
        token = request_id_var.set(rid)
        try:
            response = await call_next(request)
        finally:
            request_id_var.reset(token)
        response.headers["X-Request-Id"] = rid
        return response

    @app.get("/health", tags=["ops"])
    def health() -> dict[str, str]:
        """El proceso responde (liveness)."""
        return {"status": "ok"}

    @app.get("/ready", tags=["ops"])
    def ready() -> JSONResponse:
        """Las dependencias están disponibles (readiness)."""
        checks = {
            "database": database_is_ready(db),
            "storage": storage.is_ready(settings.media_private_bucket),
        }
        ok = all(checks.values())
        return JSONResponse(
            status_code=200 if ok else 503,
            content={
                "status": "ok" if ok else "unavailable",
                "checks": {k: "up" if v else "down" for k, v in checks.items()},
            },
        )

    salt = settings.hash_salt.get_secret_value().encode()

    def limit_ip(rule: RateRule, ip: str | None) -> None:
        subject = pseudonymize(ip, salt)
        # Sin IP conocida no se usa un contador compartido: bloquearía a todos los ciudadanos.
        if subject is not None:
            with db.begin() as conn:
                enforce(SqlRateCounter(conn), rule, subject.hex(), SystemClock().now())

    def public_read_limit(request: Request) -> None:
        """API_DESIGN §5. Solo lecturas: los envíos de cada router tienen sus propios límites."""
        if request.method in ("GET", "HEAD"):
            limit_ip(PUBLIC_READ_PER_IP, request.client.host if request.client else None)

    public_reads = [Depends(public_read_limit)]

    def locate(lat: float, lon: float, ip: str | None) -> TerritoryPath:
        limit_ip(LOCATE_PER_IP, ip)
        with db.connect() as conn:
            use_case = LocatePoint(
                PostgisTerritoryRepository(conn), settings.territory_gap_tolerance_m
            )
            return use_case.execute(lat, lon)

    def coverage() -> list[CoverageArea]:
        with db.connect() as conn:
            return PostgisTerritoryRepository(conn).coverage()

    app.include_router(geospatial_router(locate, coverage))

    cipher = AesGcmCipher(settings.mfa_encryption_key.get_secret_value())
    identity = SqlIdentityGateway(db, salt, Argon2Hasher(), cipher)
    app.include_router(identity_router(identity, settings.session_cookie_secure))

    reports = SqlReportsGateway(
        db,
        storage,
        salt,
        settings.media_private_bucket,
        settings.territory_gap_tolerance_m,
        settings.public_location_cell_m,
        settings.media_public_bucket,
    )
    app.include_router(reports_router(reports), dependencies=public_reads)
    app.include_router(
        public_map_router(PublicMap(db, settings.media_public_bucket)), dependencies=public_reads
    )
    validations = SqlValidationGateway(db, storage, salt, settings.media_private_bucket)
    app.include_router(validation_router(validations))
    staff = session_dependency(identity)
    app.include_router(build_admin_router(SqlModerationGateway(db, storage), staff))
    field_work = SqlFieldWorkGateway(db, storage, settings.media_private_bucket)
    app.include_router(critical_points_admin_router(field_work, staff))
    app.include_router(interventions_admin_router(field_work, staff))
    media = SqlMediaModerationGateway(db, storage, settings.media_public_bucket)
    app.include_router(media_router(media, staff))
    app.include_router(analytics_router(SqlAnalyticsGateway(db), staff))
    app.include_router(staff_router(SqlStaffGateway(db, Argon2Hasher()), staff))
    return app
