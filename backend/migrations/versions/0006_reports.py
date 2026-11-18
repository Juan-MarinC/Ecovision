"""reports: catálogo de categorías, reportes ciudadanos e idempotencia (DATABASE_DESIGN §3.3)

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-17
"""

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA reports")
    op.execute("""
        CREATE TABLE reports.waste_categories (
          code                text PRIMARY KEY,
          name_es             text NOT NULL,
          help_es             text NOT NULL,
          icon                text NOT NULL,
          handling            text NOT NULL CHECK (handling IN ('STANDARD','SPECIAL')),
          safety_warning_es   text,
          emergency_notice_es text,
          moderation_priority smallint NOT NULL DEFAULT 0,
          precedence          smallint NOT NULL UNIQUE,
          sort_order          smallint NOT NULL,
          active              boolean NOT NULL DEFAULT true,
          CHECK (handling <> 'SPECIAL' OR safety_warning_es IS NOT NULL)
        )
    """)
    # Decisiones Q-2, DP-1, DP-2, RN-26..RN-29 (DOMAIN_MODEL §2.1.1).
    op.execute("""
        INSERT INTO reports.waste_categories
          (code, name_es, help_es, icon, handling, safety_warning_es, emergency_notice_es,
           moderation_priority, precedence, sort_order)
        VALUES
          ('ACCUMULATED_WASTE', 'Basura acumulada',
           'Bolsas o basura de la casa amontonada o regada', 'trash-bag', 'STANDARD',
           NULL, NULL, 0, 2, 1),
          ('CONSTRUCTION_DEBRIS', 'Escombros y residuos de construcción',
           'Ladrillos, concreto, arena, baldosas o tierra de obra', 'bricks', 'STANDARD',
           NULL, NULL, 0, 4, 2),
          ('BULKY_WASTE', 'Muebles y residuos voluminosos',
           'Muebles, colchones, sofás, puertas o troncos grandes', 'sofa', 'STANDARD',
           NULL, NULL, 0, 3, 3),
          ('SPECIAL_HAZARDOUS', 'Residuos peligrosos o especiales',
           'Electrónicos, pilas, llantas, químicos, aceites, medicamentos, jeringas', 'hazard',
           'SPECIAL',
           'No toques ni muevas estos residuos. Toma la foto desde una distancia segura.',
           'Si hay peligro inmediato (derrame, fuego, olor fuerte a químicos o gas), llama a la '
           'línea de emergencias 123. EcoVision no atiende emergencias.',
           10, 5, 4),
          ('OTHER_WASTE', 'Otros residuos', 'Lo que no encaje en las demás opciones', 'other',
           'STANDARD', NULL, NULL, 0, 1, 5)
    """)

    op.execute("""
        CREATE TABLE reports.reports (
          id                             uuid PRIMARY KEY,
          public_code                    text NOT NULL UNIQUE,
          category_code                  text NOT NULL REFERENCES reports.waste_categories(code),
          special_subtype                text CHECK (special_subtype IN ('ELECTRONIC','BATTERIES',
                                           'TIRES','CHEMICALS_OILS','MEDICAL_BIOHAZARD','ASBESTOS',
                                           'UNKNOWN')),
          description                    text CHECK (char_length(description) <= 500),
          location                       geometry(Point, 4326) NOT NULL,
          location_source                text NOT NULL
                                         CHECK (location_source IN ('GPS','MANUAL','GPS_ADJUSTED')),
          location_accuracy_m            real CHECK (location_accuracy_m >= 0),
          public_location                geometry(Point, 4326) NOT NULL,
          territory_id                   uuid NOT NULL REFERENCES geo.territories(id),
          status                         text NOT NULL CHECK (status IN ('RECEIVED','UNDER_REVIEW',
                                           'NEEDS_INFO','ACCEPTED','REJECTED','DUPLICATE')),
          critical_point_id              uuid,  -- la FK a monitoring se añade en F4
          duplicate_of_id                uuid REFERENCES reports.reports(id),
          info_request_message           text,
          priority                       smallint,
          reporter_token_hash            bytea NOT NULL,
          device_hash                    bytea,
          ip_hash                        bytea,
          ai_training_consent_at         timestamptz,
          ai_training_consent_revoked_at timestamptz,
          submitted_at                   timestamptz NOT NULL,
          updated_at                     timestamptz NOT NULL,
          version                        integer NOT NULL DEFAULT 1,
          CHECK (status <> 'ACCEPTED' OR critical_point_id IS NOT NULL),
          CHECK (status <> 'DUPLICATE' OR duplicate_of_id IS NOT NULL),
          CHECK (duplicate_of_id IS NULL OR duplicate_of_id <> id),
          CHECK ((category_code = 'SPECIAL_HAZARDOUS') = (special_subtype IS NOT NULL))
        )
    """)
    for ddl in (
        "CREATE INDEX ix_reports_location ON reports.reports USING gist (location)",
        "CREATE INDEX ix_reports_location_geog ON reports.reports"
        " USING gist ((location::geography))",
        "CREATE INDEX ix_reports_public_location ON reports.reports USING gist (public_location)",
        "CREATE INDEX ix_reports_status_time ON reports.reports (status, submitted_at DESC)",
        "CREATE INDEX ix_reports_territory_status ON reports.reports (territory_id, status)",
    ):
        op.execute(ddl)

    op.execute("""
        CREATE TABLE reports.report_media (
          report_id uuid NOT NULL REFERENCES reports.reports(id),
          media_id  uuid NOT NULL UNIQUE REFERENCES media.media_objects(id),
          role      text NOT NULL CHECK (role IN ('PRIMARY','ADDITIONAL')),
          added_by  text NOT NULL CHECK (added_by IN ('REPORTER','STAFF')),
          added_at  timestamptz NOT NULL,
          PRIMARY KEY (report_id, media_id)
        )
    """)
    op.execute(
        "CREATE UNIQUE INDEX ux_report_primary_media ON reports.report_media (report_id)"
        " WHERE role = 'PRIMARY'"
    )
    op.execute("""
        CREATE TABLE reports.report_status_history (
          id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
          report_id   uuid NOT NULL REFERENCES reports.reports(id),
          from_status text,
          to_status   text NOT NULL,
          actor_type  text NOT NULL CHECK (actor_type IN ('SYSTEM','STAFF','REPORTER')),
          actor_id    uuid,
          reason_code text,
          details     jsonb,
          occurred_at timestamptz NOT NULL
        )
    """)
    op.execute(
        "CREATE INDEX ix_report_history ON reports.report_status_history (report_id, occurred_at)"
    )

    op.execute("""
        CREATE TABLE shared.idempotency_keys (
          scope           text NOT NULL,
          key             uuid NOT NULL,
          request_hash    bytea NOT NULL,
          resource_id     uuid NOT NULL,
          response_status smallint NOT NULL,
          created_at      timestamptz NOT NULL,
          expires_at      timestamptz NOT NULL,
          PRIMARY KEY (scope, key)
        )
    """)

    op.execute("GRANT USAGE ON SCHEMA reports TO ecovision_app")
    # El catálogo solo cambia por migración; el historial es append-only (RN-14).
    op.execute(
        "REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON reports.waste_categories FROM ecovision_app"
    )
    op.execute(
        "REVOKE UPDATE, DELETE, TRUNCATE ON reports.report_status_history FROM ecovision_app"
    )


def downgrade() -> None:
    op.execute("DROP TABLE shared.idempotency_keys")
    op.execute("DROP SCHEMA reports CASCADE")
