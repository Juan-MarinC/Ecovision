"""shared: contadores del limitador de frecuencia (API_DESIGN §5, T-2.12)

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-17
"""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ventana fija: una fila por clave seudonimizada y ventana. Se purga periódicamente.
    op.execute("""
        CREATE TABLE shared.rate_limit_buckets (
          bucket_key   text NOT NULL,
          window_start timestamptz NOT NULL,
          count        integer NOT NULL,
          PRIMARY KEY (bucket_key, window_start)
        )
    """)
    op.execute("CREATE INDEX ix_rate_limit_window ON shared.rate_limit_buckets (window_start)")


def downgrade() -> None:
    op.execute("DROP TABLE shared.rate_limit_buckets")
