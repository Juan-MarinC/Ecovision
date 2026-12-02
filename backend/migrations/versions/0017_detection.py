"""detection: análisis automáticos de fotos en modo sombra (F5a, ADR-0003)

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-02
"""

from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA detection")
    # Un análisis por foto y modelo. Solo lo ve el personal; nunca decide estados (ARCHITECTURE §8).
    # Si se borra la foto (retención), su análisis se va con ella.
    op.execute("""
        CREATE TABLE detection.image_analyses (
          id              uuid PRIMARY KEY,
          media_id        uuid NOT NULL REFERENCES media.media_objects(id) ON DELETE CASCADE,
          status          text NOT NULL CHECK (status IN ('COMPLETED', 'FAILED')),
          model_name      text,
          model_version   text,
          dataset_version text,
          quality         jsonb,
          summary         jsonb,
          error_code      text,
          completed_at    timestamptz NOT NULL,
          CHECK ((status = 'COMPLETED') = (model_name IS NOT NULL AND model_version IS NOT NULL
                                            AND quality IS NOT NULL)),
          CHECK ((status = 'FAILED') = (error_code IS NOT NULL))
        )
    """)
    op.execute(
        "CREATE INDEX ix_image_analyses_media ON detection.image_analyses"
        " (media_id, completed_at DESC)"
    )
    op.execute("""
        CREATE TABLE detection.detections (
          id          uuid PRIMARY KEY,
          analysis_id uuid NOT NULL REFERENCES detection.image_analyses(id) ON DELETE CASCADE,
          label       text NOT NULL,
          confidence  numeric(4,3) NOT NULL CHECK (confidence BETWEEN 0 AND 1),
          bbox_x      real NOT NULL CHECK (bbox_x BETWEEN 0 AND 1),
          bbox_y      real NOT NULL CHECK (bbox_y BETWEEN 0 AND 1),
          bbox_w      real NOT NULL CHECK (bbox_w BETWEEN 0 AND 1),
          bbox_h      real NOT NULL CHECK (bbox_h BETWEEN 0 AND 1)
        )
    """)
    op.execute("CREATE INDEX ix_detections_analysis ON detection.detections (analysis_id)")
    op.execute("GRANT USAGE ON SCHEMA detection TO ecovision_app")


def downgrade() -> None:
    op.execute("DROP SCHEMA detection CASCADE")
