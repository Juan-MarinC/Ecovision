"""Cableado de detection (ADR-0003, modo sombra): cada foto que sube un ciudadano deja un evento en
el outbox; el worker se la pasa al ai-engine por URL prefirmada y guarda la sugerencia, que solo ve
el personal en la ficha del reporte."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, Engine

from ecovision.modules.detection.application.use_cases import AnalyzePhoto, ImageAnalyzer
from ecovision.modules.detection.infrastructure.postgres import SqlAnalysisRepository
from ecovision.shared.infrastructure.media_repository_sql import SqlMediaRepository
from ecovision.shared.infrastructure.s3_storage import S3Storage
from ecovision.shared.kernel import Clock
from ecovision.shared.outbox import Handler, OutboxEvent

CITIZEN_PHOTO_STORED = "media.citizen_photo_stored"
IMAGE_URL_TTL_S = 300  # [H] lo justo para que el motor la descargue


def citizen_photo_stored(media_id: UUID, now: datetime) -> OutboxEvent:
    return OutboxEvent(CITIZEN_PHOTO_STORED, "media", media_id, {"media_id": str(media_id)}, now)


@dataclass
class PrivateImages:
    conn: Connection
    storage: S3Storage

    def url_for(self, media_id: UUID) -> str | None:
        location = SqlMediaRepository(self.conn).original_location(media_id)
        if location is None:
            return None
        return self.storage.presigned_get_url(*location, IMAGE_URL_TTL_S)


def analyze_photo_handler(
    engine: Engine, storage: S3Storage, analyzer: ImageAnalyzer, clock: Clock
) -> Handler:
    def handle(event: OutboxEvent) -> None:
        with engine.begin() as conn:
            AnalyzePhoto(
                analyzer, PrivateImages(conn, storage), SqlAnalysisRepository(conn), clock
            ).execute(UUID(event.payload["media_id"]))

    return handle
