"""identity: el segundo factor se verifica por sesión, no por usuario

Revision ID: 0012
Revises: 0011
Create Date: 2026-11-18
"""

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Una sesión solo cuenta como verificada si se creó con un código válido o si en ella se
    # completó el alta. Así, activar el TOTP no "asciende" sesiones abiertas antes sin código.
    op.execute(
        "ALTER TABLE identity.sessions ADD COLUMN mfa_verified boolean NOT NULL DEFAULT false"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE identity.sessions DROP COLUMN mfa_verified")
