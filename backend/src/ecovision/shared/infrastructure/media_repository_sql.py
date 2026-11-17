from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.shared.media import SanitizedImage


class SqlMediaRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def add_original(
        self, media_id: UUID, bucket: str, key: str, image: SanitizedImage, now: datetime
    ) -> None:
        # Visibilidad PRIVATE y moderación PENDING por defecto (ADR-0011).
        self._conn.execute(
            text("""INSERT INTO media.media_objects
                      (id, kind, bucket, object_key, mime_type, size_bytes, width, height,
                       sha256, phash, uploaded_at)
                    VALUES (:id, 'ORIGINAL_SANITIZED', :bucket, :key, :mime, :size, :w, :h,
                            :sha, :phash, :now)"""),
            {
                "id": media_id,
                "bucket": bucket,
                "key": key,
                "mime": image.mime_type,
                "size": len(image.content),
                "w": image.width,
                "h": image.height,
                "sha": image.sha256,
                "phash": image.phash,
                "now": now,
            },
        )
