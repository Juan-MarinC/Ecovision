"""media: rellenar las zonas borradas de las versiones públicas anteriores a 0014

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-01
"""

from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

# Cada aprobación (MEDIA_APPROVED) crea la versión pública vigente de su foto, así que la última
# aprobación de la foto describe la versión visible. Sus zonas: `blur_regions_applied` desde 0014
# (anteriores + nuevas); antes, `blur_regions` (sin suma, eran todas las aplicadas). Aprobaciones
# anteriores al desenfoque no llevan zonas: nada se borró → []. Solo toca filas vacías
# (idempotente). Lo que no se pueda saber queda NULL y la app no republica (ADR-0011).
BACKFILL = """
UPDATE media.media_objects d
SET blur_regions = COALESCE(
      (SELECT COALESCE(a.after -> 'blur_regions_applied', a.after -> 'blur_regions')
         FROM audit.audit_log a
        WHERE a.resource_type = 'media' AND a.resource_id = d.parent_id
          AND a.action = 'MEDIA_APPROVED'
        ORDER BY a.occurred_at DESC, a.id DESC LIMIT 1),
      '[]'::jsonb)
WHERE d.kind = 'PUBLIC_DERIVATIVE' AND d.visibility = 'PUBLIC' AND d.blur_regions IS NULL
"""


def upgrade() -> None:
    op.execute(BACKFILL)


def downgrade() -> None:
    pass  # rellenar datos no se deshace: las zonas son correctas con o sin esta migración
