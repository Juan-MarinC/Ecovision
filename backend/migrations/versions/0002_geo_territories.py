"""geo: fuentes de datos y jerarquía territorial versionada (DATABASE_DESIGN §3.1, ADR-0005)

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-17
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA geo")
    op.execute("""
        CREATE TABLE geo.data_sources (
          id               uuid PRIMARY KEY,
          name             text NOT NULL UNIQUE,
          publisher        text NOT NULL,
          url              text NOT NULL,
          license          text,
          license_verified boolean NOT NULL DEFAULT false,
          retrieved_at     timestamptz NOT NULL,
          notes            text
        )
    """)
    op.execute("""
        CREATE TABLE geo.territories (
          id                uuid PRIMARY KEY,
          level             text NOT NULL
                            CHECK (level IN ('METRO_AREA','MUNICIPALITY','COMMUNE','NEIGHBORHOOD')),
          subtype           text,
          parent_id         uuid REFERENCES geo.territories(id),
          official_code     text NOT NULL,
          name              text NOT NULL,
          geom              geometry(MultiPolygon, 4326) NOT NULL CHECK (ST_IsValid(geom)),
          source_id         uuid NOT NULL REFERENCES geo.data_sources(id),
          source_feature_id text,
          source_updated_at date,
          valid_from        timestamptz NOT NULL,
          valid_to          timestamptz,
          reporting_enabled boolean NOT NULL DEFAULT false,
          CHECK (valid_to IS NULL OR valid_to > valid_from),
          -- Los niveles inferiores siempre cuelgan de un padre. Un municipio puede no tenerlo
          -- mientras no exista una fuente verificada del polígono del Valle de Aburrá.
          CHECK (level IN ('METRO_AREA','MUNICIPALITY') OR parent_id IS NOT NULL)
        )
    """)
    # Un código oficial es único entre hermanos y dentro de una misma versión.
    op.execute("""
        CREATE UNIQUE INDEX ux_territories_code_version
          ON geo.territories (level, parent_id, official_code, valid_from) NULLS NOT DISTINCT
    """)
    op.execute("""
        CREATE UNIQUE INDEX ux_territories_current_code
          ON geo.territories (level, parent_id, official_code) NULLS NOT DISTINCT
          WHERE valid_to IS NULL
    """)
    op.execute(
        "CREATE INDEX ix_territories_geom_current ON geo.territories USING gist (geom)"
        " WHERE valid_to IS NULL"
    )
    op.execute(
        "CREATE INDEX ix_territories_geog_current ON geo.territories"
        " USING gist ((geom::geography)) WHERE valid_to IS NULL"
    )
    op.execute("CREATE INDEX ix_territories_parent ON geo.territories (parent_id)")

    op.execute("GRANT USAGE ON SCHEMA geo TO ecovision_app")


def downgrade() -> None:
    op.execute("DROP SCHEMA geo CASCADE")
