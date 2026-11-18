"""analytics: vistas de solo lectura para los indicadores básicos (DATABASE_DESIGN §4)

Revision ID: 0010
Revises: 0009
Create Date: 2026-11-18
"""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA analytics")
    # Hechos mínimos, sin datos personales ni ubicaciones: analytics no lee las tablas de los
    # módulos. RN-31: los pendientes están en v_report_facts, nunca en v_critical_point_facts.
    op.execute("""
        CREATE VIEW analytics.v_report_facts AS
        SELECT id, public_code, category_code, status, territory_id, submitted_at
        FROM reports.reports
    """)
    op.execute("""
        CREATE VIEW analytics.v_critical_point_facts AS
        SELECT id, status, territory_id, recurrence_count, opened_at, resolved_at
        FROM monitoring.critical_points
    """)
    op.execute("""
        CREATE VIEW analytics.v_intervention_facts AS
        SELECT i.id, i.status, p.territory_id, i.started_at, i.completed_at
        FROM interventions.interventions i
        JOIN monitoring.critical_points p ON p.id = i.critical_point_id
    """)
    op.execute("GRANT USAGE ON SCHEMA analytics TO ecovision_app")
    op.execute(
        "REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA analytics"
        " FROM ecovision_app"
    )


def downgrade() -> None:
    op.execute("DROP SCHEMA analytics CASCADE")
