"""validation: el hash de dispositivo se borra pasado su plazo de retención

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-01
"""

from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # PRIVACY_COMPLIANCE §3: el seudónimo del dispositivo se guarda 90 días [H]. RN-15 solo lo
    # consulta en las últimas 24 h, así que después la purga lo deja en NULL (bootstrap/retention).
    op.execute("ALTER TABLE validation.validations ALTER COLUMN device_hash DROP NOT NULL")


def downgrade() -> None:
    # Lo purgado no se recupera: un valor de relleno que ningún dispositivo real produce.
    op.execute(
        "UPDATE validation.validations SET device_hash = decode(repeat('00', 32), 'hex')"
        " WHERE device_hash IS NULL"
    )
    op.execute("ALTER TABLE validation.validations ALTER COLUMN device_hash SET NOT NULL")
