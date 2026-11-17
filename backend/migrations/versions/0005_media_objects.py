"""media: objetos de imagen saneados y su moderación (DATABASE_DESIGN §3.2, ADR-0011)

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-17
"""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA media")
    op.execute("""
        CREATE TABLE media.media_objects (
          id                uuid PRIMARY KEY,
          kind              text NOT NULL
                            CHECK (kind IN ('ORIGINAL_SANITIZED','PUBLIC_DERIVATIVE','THUMBNAIL')),
          parent_id         uuid REFERENCES media.media_objects(id),
          bucket            text NOT NULL,
          object_key        text NOT NULL,
          mime_type         text NOT NULL
                            CHECK (mime_type IN ('image/jpeg','image/png','image/webp')),
          size_bytes        integer NOT NULL CHECK (size_bytes > 0),
          width             integer NOT NULL CHECK (width > 0),
          height            integer NOT NULL CHECK (height > 0),
          sha256            bytea NOT NULL,
          phash             bigint,
          visibility        text NOT NULL DEFAULT 'PRIVATE'
                            CHECK (visibility IN ('PRIVATE','PUBLIC')),
          moderation_status text NOT NULL DEFAULT 'PENDING'
                            CHECK (moderation_status IN ('PENDING','APPROVED','REJECTED')),
          moderated_by      uuid REFERENCES identity.users(id),
          moderated_at      timestamptz,
          uploaded_at       timestamptz NOT NULL,
          retention_until   timestamptz,
          UNIQUE (bucket, object_key)
        )
    """)
    op.execute("CREATE INDEX ix_media_sha256 ON media.media_objects (sha256)")
    op.execute("CREATE INDEX ix_media_phash ON media.media_objects (phash)")
    op.execute(
        "CREATE INDEX ix_media_pending ON media.media_objects (uploaded_at)"
        " WHERE moderation_status = 'PENDING'"
    )
    op.execute("GRANT USAGE ON SCHEMA media TO ecovision_app")


def downgrade() -> None:
    op.execute("DROP SCHEMA media CASCADE")
