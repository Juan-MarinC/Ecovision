"""validation: aportes ciudadanos sobre reportes y lugares (DATABASE_DESIGN §3.5)

Revision ID: 0009
Revises: 0008
Create Date: 2026-11-18
"""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA validation")
    # Polimorfismo con dos FK nulables + CHECK: conserva la integridad referencial real.
    op.execute("""
        CREATE TABLE validation.validations (
          id                uuid PRIMARY KEY,
          target_type       text NOT NULL CHECK (target_type IN ('REPORT','CRITICAL_POINT')),
          report_id         uuid REFERENCES reports.reports(id),
          critical_point_id uuid REFERENCES monitoring.critical_points(id),
          kind              text NOT NULL
                            CHECK (kind IN ('STILL_PRESENT','APPEARS_CLEAN','PHOTO_ONLY')),
          media_id          uuid UNIQUE REFERENCES media.media_objects(id),
          user_id           uuid,  -- cuentas ciudadanas pendientes (Q-7)
          device_hash       bytea NOT NULL,
          ip_hash           bytea,
          flagged           boolean NOT NULL DEFAULT false,
          created_at        timestamptz NOT NULL,
          CHECK ((target_type = 'REPORT') = (report_id IS NOT NULL)),
          CHECK (num_nonnulls(report_id, critical_point_id) = 1),
          CHECK (kind <> 'PHOTO_ONLY' OR media_id IS NOT NULL)
        )
    """)
    for ddl in (
        "CREATE INDEX ix_validations_report ON validation.validations"
        " (report_id, created_at DESC) WHERE report_id IS NOT NULL",
        "CREATE INDEX ix_validations_point ON validation.validations"
        " (critical_point_id, created_at DESC) WHERE critical_point_id IS NOT NULL",
        "CREATE INDEX ix_validations_device ON validation.validations"
        " (device_hash, created_at DESC)",
    ):
        op.execute(ddl)
    op.execute("GRANT USAGE ON SCHEMA validation TO ecovision_app")
    # Inmutables salvo `flagged` (DOMAIN_MODEL §5): la app no borra aportes ciudadanos.
    op.execute("REVOKE DELETE, TRUNCATE ON validation.validations FROM ecovision_app")


def downgrade() -> None:
    op.execute("DROP SCHEMA validation CASCADE")
