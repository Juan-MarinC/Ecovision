"""media: zonas borradas en cada versión pública

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-01
"""

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # La versión pública se genera desde el original privado, que no tiene nada borrado. Para que
    # volver a publicar nunca destape una zona ya borrada, cada derivada guarda las suyas y la
    # siguiente las suma (ADR-0011). Fracciones de la foto, [[x, y, w, h], ...]: sin datos
    # personales.
    op.execute("ALTER TABLE media.media_objects ADD COLUMN blur_regions jsonb")


def downgrade() -> None:
    op.execute("ALTER TABLE media.media_objects DROP COLUMN blur_regions")
