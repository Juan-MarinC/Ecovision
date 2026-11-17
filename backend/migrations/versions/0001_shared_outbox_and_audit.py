"""shared: outbox transaccional y auditoría append-only (ADR-0004, ARCHITECTURE §9)

Revision ID: 0001
Revises:
Create Date: 2026-11-17
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Las extensiones las crea el superusuario (infra/db/init); aquí solo se exige que existan.
    op.execute("""
        DO $$ BEGIN
          IF NOT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'postgis')
             OR NOT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'citext') THEN
            RAISE EXCEPTION 'Faltan las extensiones postgis/citext (ver infra/db/init/01-roles.sh)';
          END IF;
        END $$;
    """)

    op.execute("CREATE SCHEMA shared")
    op.execute("""
        CREATE TABLE shared.outbox (
          id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
          event_id       uuid NOT NULL UNIQUE,
          event_type     text NOT NULL,
          schema_version smallint NOT NULL DEFAULT 1,
          aggregate_type text NOT NULL,
          aggregate_id   uuid NOT NULL,
          payload        jsonb NOT NULL,
          occurred_at    timestamptz NOT NULL,
          available_at   timestamptz NOT NULL DEFAULT now(),
          attempts       smallint NOT NULL DEFAULT 0,
          last_error     text,
          processed_at   timestamptz
        )
    """)
    op.execute(
        "CREATE INDEX ix_outbox_pending ON shared.outbox (available_at) WHERE processed_at IS NULL"
    )

    op.execute("CREATE SCHEMA audit")
    op.execute("""
        CREATE TABLE audit.audit_log (
          id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
          occurred_at   timestamptz NOT NULL DEFAULT now(),
          actor_type    text NOT NULL CHECK (actor_type IN ('SYSTEM','STAFF','REPORTER')),
          actor_id      uuid,
          action        text NOT NULL,
          resource_type text,
          resource_id   uuid,
          before        jsonb,
          after         jsonb,
          request_id    text,
          ip_hash       bytea
        )
    """)
    op.execute(
        "CREATE INDEX ix_audit_resource"
        " ON audit.audit_log (resource_type, resource_id, occurred_at)"
    )
    op.execute("CREATE INDEX ix_audit_actor ON audit.audit_log (actor_id, occurred_at)")

    op.execute("GRANT USAGE ON SCHEMA shared, audit TO ecovision_app")
    # Append-only: la aplicación puede insertar y leer, nunca modificar ni borrar la auditoría.
    op.execute("REVOKE UPDATE, DELETE, TRUNCATE ON audit.audit_log FROM ecovision_app")


def downgrade() -> None:
    op.execute("DROP SCHEMA audit CASCADE")
    op.execute("DROP SCHEMA shared CASCADE")
