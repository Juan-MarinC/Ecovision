"""identity: contraseña temporal que hay que cambiar al entrar

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-01
"""

from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Al crear una persona o restablecer su contraseña desde el panel, el servidor genera una
    # contraseña temporal: hasta cambiarla, la sesión solo sirve para eso (ADR-0008).
    op.execute(
        "ALTER TABLE identity.users"
        " ADD COLUMN password_change_required boolean NOT NULL DEFAULT false"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE identity.users DROP COLUMN password_change_required")
