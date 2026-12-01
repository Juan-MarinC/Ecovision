"""Moderación de fotos (ADR-0011, API_DESIGN §3.3) y URLs públicas de las aprobadas.

Una foto pertenece a un reporte o a una intervención: el permiso se comprueba sobre el
territorio de su dueño. Las versiones públicas las sirve el proxy en /<bucket>/<clave>."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import Connection, Engine

from ecovision.bootstrap.rbac import require_in_territory
from ecovision.modules.identity.application.use_cases import AuthenticatedSession
from ecovision.modules.identity.domain.model import Permission
from ecovision.modules.interventions.infrastructure.postgres import (
    PostgresInterventionRepository,
)
from ecovision.modules.reports.infrastructure.postgres import PostgresReportRepository
from ecovision.shared.infrastructure.audit_sql import SqlAuditLog
from ecovision.shared.infrastructure.media_repository_sql import SqlMediaRepository
from ecovision.shared.infrastructure.pillow_sanitizer import PillowSanitizer
from ecovision.shared.infrastructure.s3_storage import S3Storage
from ecovision.shared.kernel import Clock, SystemClock
from ecovision.shared.media import (
    MAX_BLUR_REGIONS,
    BlurRegion,
    MediaNotFound,
    ModeratePhoto,
    ModerationDecision,
)


def public_urls(conn: Connection, bucket: str, media_ids: Sequence[UUID]) -> list[str]:
    """URLs públicas de las fotos aprobadas, en el mismo orden; las demás no aparecen."""
    keys = SqlMediaRepository(conn).public_keys(list(media_ids))
    return [f"/{bucket}/{keys[m]}" for m in media_ids if m in keys]


@dataclass
class SqlMediaModerationGateway:
    engine: Engine
    storage: S3Storage
    public_bucket: str
    clock: Clock = SystemClock()

    def moderate(
        self,
        session: AuthenticatedSession,
        media_id: UUID,
        decision: ModerationDecision,
        reason: str | None,
        blur: Sequence[BlurRegion] = (),
    ) -> str:
        with self.engine.begin() as conn:
            territory = PostgresReportRepository(conn).territory_of_media(
                media_id
            ) or PostgresInterventionRepository(conn).territory_of_media(media_id)
            if territory is None:
                raise MediaNotFound("No existe esa foto")
            require_in_territory(conn, session, Permission.MEDIA_MODERATE, territory)
            return ModeratePhoto(
                PillowSanitizer(),
                self.storage,
                SqlMediaRepository(conn),
                SqlAuditLog(conn),
                self.clock,
                self.public_bucket,
            ).execute(
                media_id, decision, actor_id=session.principal.user_id, reason=reason, blur=blur
            )


class BlurRegionIn(BaseModel):
    """Fracciones del ancho y el alto de la foto (0 a 1), medidas sobre la foto privada."""

    x: float = Field(ge=0, lt=1)
    y: float = Field(ge=0, lt=1)
    w: float = Field(gt=0, le=1)
    h: float = Field(gt=0, le=1)


class ModerationIn(BaseModel):
    decision: ModerationDecision
    reason: str | None = Field(default=None, max_length=1000)
    blur_regions: list[BlurRegionIn] = Field(default_factory=list, max_length=MAX_BLUR_REGIONS)


class ModerationOut(BaseModel):
    moderation_status: str


def build_router(gateway: SqlMediaModerationGateway, auth: Callable[..., Any]) -> APIRouter:
    router = APIRouter(prefix="/api/v1/admin/media", tags=["admin-media"])
    Session = Annotated[AuthenticatedSession, Depends(auth)]

    @router.post("/{media_id}/moderation", response_model=ModerationOut)
    def moderate(session: Session, media_id: UUID, body: ModerationIn) -> ModerationOut:
        """Aprobar publica una versión reducida, sin metadatos y con las zonas de `blur_regions`
        borradas (rostros, placas). Aprobar otra vez una foto ya publicada, con zonas, reemplaza su
        versión pública. Rechazar una aprobada la retira (ADR-0011)."""
        blur = [BlurRegion(r.x, r.y, r.w, r.h) for r in body.blur_regions]
        return ModerationOut(
            moderation_status=gateway.moderate(session, media_id, body.decision, body.reason, blur)
        )

    return router
