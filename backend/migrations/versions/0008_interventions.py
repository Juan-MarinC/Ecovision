"""interventions mínimas y verificaciones de limpieza (DATABASE_DESIGN §3.4, §3.6)

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-18
"""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA interventions")
    op.execute("""
        CREATE TABLE interventions.interventions (
          id                uuid PRIMARY KEY,
          critical_point_id uuid NOT NULL REFERENCES monitoring.critical_points(id),
          organization_id   uuid REFERENCES identity.organizations(id),
          responsible_name  text CHECK (char_length(responsible_name) <= 200),
          status            text NOT NULL
                            CHECK (status IN ('PLANNED','IN_PROGRESS','COMPLETED','CANCELLED')),
          planned_date      date,
          started_at        timestamptz,
          completed_at      timestamptz,
          observations      text CHECK (char_length(observations) <= 2000),
          created_by        uuid NOT NULL REFERENCES identity.users(id),
          created_at        timestamptz NOT NULL,
          version           integer NOT NULL DEFAULT 1,
          CHECK (organization_id IS NOT NULL OR responsible_name IS NOT NULL),
          CHECK (completed_at IS NULL OR started_at IS NULL OR completed_at >= started_at),
          CHECK (status <> 'COMPLETED' OR completed_at IS NOT NULL)
        )
    """)
    op.execute(
        "CREATE INDEX ix_interventions_point ON interventions.interventions"
        " (critical_point_id, status)"
    )
    op.execute("""
        CREATE TABLE interventions.intervention_media (
          intervention_id uuid NOT NULL REFERENCES interventions.interventions(id),
          media_id        uuid NOT NULL UNIQUE REFERENCES media.media_objects(id),
          phase           text NOT NULL CHECK (phase IN ('BEFORE','AFTER')),
          added_at        timestamptz NOT NULL,
          PRIMARY KEY (intervention_id, media_id)
        )
    """)
    op.execute("""
        CREATE TABLE interventions.intervention_status_history (
          id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
          intervention_id uuid NOT NULL REFERENCES interventions.interventions(id),
          from_status     text,
          to_status       text NOT NULL,
          actor_type      text NOT NULL CHECK (actor_type IN ('SYSTEM','STAFF')),
          actor_id        uuid,
          reason_code     text,
          occurred_at     timestamptz NOT NULL
        )
    """)
    op.execute(
        "CREATE INDEX ix_intervention_history ON interventions.intervention_status_history"
        " (intervention_id, occurred_at)"
    )
    op.execute("""
        CREATE TABLE monitoring.cleanup_verifications (
          id                 uuid PRIMARY KEY,
          critical_point_id  uuid NOT NULL REFERENCES monitoring.critical_points(id),
          intervention_id    uuid REFERENCES interventions.interventions(id),
          decision           text NOT NULL CHECK (decision IN ('APPROVED','REJECTED')),
          -- Referencias inmutables; su pertenencia al punto se valida en el caso de uso.
          evidence_media_ids uuid[] NOT NULL,
          notes              text CHECK (char_length(notes) <= 2000),
          verified_by        uuid NOT NULL REFERENCES identity.users(id),
          verified_at        timestamptz NOT NULL,
          -- RN-12: no se aprueba sin evidencia.
          CHECK (decision <> 'APPROVED' OR cardinality(evidence_media_ids) > 0)
        )
    """)
    op.execute(
        "CREATE INDEX ix_cleanup_verifications_point ON monitoring.cleanup_verifications"
        " (critical_point_id, verified_at)"
    )

    op.execute("GRANT USAGE ON SCHEMA interventions TO ecovision_app")
    # RN-14 y auditoría: historial y verificaciones son append-only.
    for table in (
        "interventions.intervention_status_history",
        "interventions.intervention_media",
        "monitoring.cleanup_verifications",
    ):
        op.execute(f"REVOKE UPDATE, DELETE, TRUNCATE ON {table} FROM ecovision_app")


def downgrade() -> None:
    op.execute("DROP TABLE monitoring.cleanup_verifications")
    op.execute("DROP SCHEMA interventions CASCADE")
