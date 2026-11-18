"""identity: TOTP del personal (alta pendiente y protección contra repetición)

Revision ID: 0011
Revises: 0010
Create Date: 2026-11-18
"""

from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # mfa_secret_enc (cifrado) ya existe desde 0003. El secreto pendiente vive aparte hasta que
    # la persona confirma con un código válido; mfa_last_step impide reutilizar un código.
    op.execute("ALTER TABLE identity.users ADD COLUMN mfa_pending_enc bytea")
    op.execute("ALTER TABLE identity.users ADD COLUMN mfa_last_step bigint")


def downgrade() -> None:
    op.execute("ALTER TABLE identity.users DROP COLUMN mfa_last_step")
    op.execute("ALTER TABLE identity.users DROP COLUMN mfa_pending_enc")
