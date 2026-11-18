"""monitoring: puntos críticos e historial de estados (DATABASE_DESIGN §3.4)

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-17
"""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA monitoring")
    op.execute("""
        CREATE TABLE monitoring.critical_points (
          id                    uuid PRIMARY KEY,
          public_code           text NOT NULL UNIQUE,
          location              geometry(Point, 4326) NOT NULL,
          public_location       geometry(Point, 4326) NOT NULL,
          territory_id          uuid NOT NULL REFERENCES geo.territories(id),
          status                text NOT NULL CHECK (status IN ('CONFIRMED','IN_INTERVENTION',
                                  'CLEANUP_PENDING_VERIFICATION','RESOLVED')),
          recurrence_count      integer NOT NULL DEFAULT 0 CHECK (recurrence_count >= 0),
          opened_at             timestamptz NOT NULL,
          resolved_at           timestamptz,
          last_status_change_at timestamptz NOT NULL,
          version               integer NOT NULL DEFAULT 1,
          CHECK ((status = 'RESOLVED') = (resolved_at IS NOT NULL))
        )
    """)
    for ddl in (
        "CREATE INDEX ix_cp_location ON monitoring.critical_points USING gist (location)",
        "CREATE INDEX ix_cp_location_geog ON monitoring.critical_points"
        " USING gist ((location::geography))",
        "CREATE INDEX ix_cp_public_location ON monitoring.critical_points"
        " USING gist (public_location)",
        "CREATE INDEX ix_cp_territory_status ON monitoring.critical_points (territory_id, status)",
    ):
        op.execute(ddl)
    op.execute("""
        CREATE TABLE monitoring.critical_point_status_history (
          id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
          critical_point_id uuid NOT NULL REFERENCES monitoring.critical_points(id),
          from_status       text,
          to_status         text NOT NULL,
          actor_type        text NOT NULL CHECK (actor_type IN ('SYSTEM','STAFF','REPORTER')),
          actor_id          uuid,
          reason_code       text,
          details           jsonb,
          occurred_at       timestamptz NOT NULL
        )
    """)
    op.execute(
        "CREATE INDEX ix_cp_history ON monitoring.critical_point_status_history"
        " (critical_point_id, occurred_at)"
    )
    # Ahora existe la tabla destino: el reporte aceptado apunta a su punto crítico.
    op.execute("""
        ALTER TABLE reports.reports
          ADD CONSTRAINT fk_reports_critical_point
          FOREIGN KEY (critical_point_id) REFERENCES monitoring.critical_points(id)
    """)
    op.execute("CREATE INDEX ix_reports_critical_point ON reports.reports (critical_point_id)")

    op.execute("GRANT USAGE ON SCHEMA monitoring TO ecovision_app")
    # RN-14: el historial de estados es append-only.
    op.execute(
        "REVOKE UPDATE, DELETE, TRUNCATE ON monitoring.critical_point_status_history"
        " FROM ecovision_app"
    )


def downgrade() -> None:
    op.execute("DROP INDEX reports.ix_reports_critical_point")
    op.execute("ALTER TABLE reports.reports DROP CONSTRAINT fk_reports_critical_point")
    op.execute("DROP SCHEMA monitoring CASCADE")
