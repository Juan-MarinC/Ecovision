import json
from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.shared.media import BlurRegion, MediaRecord, SanitizedImage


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

    def original_location(self, media_id: UUID) -> tuple[str, str] | None:
        """(bucket, clave) de la foto privada saneada."""
        row = self._conn.execute(
            text("""SELECT bucket, object_key FROM media.media_objects
                    WHERE id = :id AND kind = 'ORIGINAL_SANITIZED'"""),
            {"id": media_id},
        ).one_or_none()
        return (row.bucket, row.object_key) if row else None

    # --- Moderación (ADR-0011) ---------------------------------------------------------------

    def for_moderation(self, media_id: UUID) -> MediaRecord | None:
        row = self._conn.execute(
            text("""SELECT o.id, o.bucket, o.object_key, o.moderation_status,
                           d.id AS d_id, d.bucket AS d_bucket, d.object_key AS d_key,
                           d.blur_regions AS d_blur
                    FROM media.media_objects o
                    LEFT JOIN media.media_objects d
                      ON d.parent_id = o.id AND d.kind = 'PUBLIC_DERIVATIVE'
                     AND d.visibility = 'PUBLIC'
                    WHERE o.id = :id AND o.kind = 'ORIGINAL_SANITIZED'
                    FOR UPDATE OF o"""),
            {"id": media_id},
        ).one_or_none()
        if row is None:
            return None
        derivative = (row.d_id, row.d_bucket, row.d_key) if row.d_id else None
        # Sin versión pública no hay zonas (); con versión pero sin registro, se desconocen (None).
        known = not (row.d_id and row.d_blur is None)
        blur = tuple(BlurRegion(*r) for r in row.d_blur or ()) if known else None
        return MediaRecord(
            row.id, row.bucket, row.object_key, row.moderation_status, derivative, blur
        )

    def set_moderation(self, media_id: UUID, status: str, actor_id: UUID, now: datetime) -> None:
        self._conn.execute(
            text("""UPDATE media.media_objects
                    SET moderation_status = :s, moderated_by = :by, moderated_at = :now
                    WHERE id = :id"""),
            {"s": status, "by": actor_id, "now": now, "id": media_id},
        )

    def add_public_derivative(
        self,
        derivative_id: UUID,
        parent_id: UUID,
        bucket: str,
        key: str,
        image: SanitizedImage,
        actor_id: UUID,
        now: datetime,
        blur: Sequence[BlurRegion] = (),
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO media.media_objects
                      (id, kind, parent_id, bucket, object_key, mime_type, size_bytes, width,
                       height, sha256, phash, visibility, moderation_status, moderated_by,
                       moderated_at, uploaded_at, blur_regions)
                    VALUES (:id, 'PUBLIC_DERIVATIVE', :parent, :bucket, :key, :mime, :size, :w,
                            :h, :sha, :phash, 'PUBLIC', 'APPROVED', :by, :now, :now,
                            CAST(:blur AS jsonb))"""),
            {
                "id": derivative_id,
                "parent": parent_id,
                "bucket": bucket,
                "key": key,
                "mime": image.mime_type,
                "size": len(image.content),
                "w": image.width,
                "h": image.height,
                "sha": image.sha256,
                "phash": image.phash,
                "by": actor_id,
                "now": now,
                "blur": json.dumps([[r.x, r.y, r.w, r.h] for r in blur]),
            },
        )

    def withdraw_derivative(self, derivative_id: UUID, actor_id: UUID, now: datetime) -> None:
        self._conn.execute(
            text("""UPDATE media.media_objects
                    SET visibility = 'PRIVATE', moderation_status = 'REJECTED',
                        moderated_by = :by, moderated_at = :now
                    WHERE id = :id"""),
            {"by": actor_id, "now": now, "id": derivative_id},
        )

    def public_keys(self, parent_ids: list[UUID]) -> dict[UUID, str]:
        """Clave pública de cada original aprobado (solo derivadas visibles)."""
        rows = self._conn.execute(
            text("""SELECT parent_id, object_key FROM media.media_objects
                    WHERE parent_id = ANY(:ids) AND kind = 'PUBLIC_DERIVATIVE'
                      AND visibility = 'PUBLIC' AND moderation_status = 'APPROVED'"""),
            {"ids": parent_ids},
        ).all()
        return {r.parent_id: r.object_key for r in rows}
