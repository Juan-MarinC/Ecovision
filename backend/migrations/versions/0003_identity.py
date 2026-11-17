"""identity: personal, organizaciones, roles con alcance territorial y sesiones (ADR-0008)

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-17
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA identity")
    op.execute("""
        CREATE TABLE identity.users (
          id             uuid PRIMARY KEY,
          email          citext NOT NULL UNIQUE,
          password_hash  text NOT NULL,
          display_name   text,
          status         text NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','DISABLED')),
          mfa_secret_enc bytea,
          failed_logins  smallint NOT NULL DEFAULT 0,
          locked_until   timestamptz,
          created_at     timestamptz NOT NULL,
          last_login_at  timestamptz
        )
    """)
    op.execute("""
        CREATE TABLE identity.roles (
          code        text PRIMARY KEY,
          description text NOT NULL
        )
    """)
    op.execute("""
        INSERT INTO identity.roles (code, description) VALUES
          ('ADMIN', 'Administración global de la plataforma'),
          ('MODERATOR', 'Moderación de reportes y puntos críticos en su territorio'),
          ('ORG_OPERATOR', 'Intervenciones de su organización'),
          ('ANALYST', 'Consulta de indicadores (solo lectura)')
    """)
    op.execute("""
        CREATE TABLE identity.organizations (
          id         uuid PRIMARY KEY,
          name       text NOT NULL,
          type       text NOT NULL
                     CHECK (type IN ('PUBLIC_ENTITY','NGO','COMMUNITY_GROUP','COMPANY')),
          status     text NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','DISABLED')),
          created_at timestamptz NOT NULL
        )
    """)
    op.execute("""
        CREATE TABLE identity.user_roles (
          id              uuid PRIMARY KEY,
          user_id         uuid NOT NULL REFERENCES identity.users(id),
          role_code       text NOT NULL REFERENCES identity.roles(code),
          territory_id    uuid REFERENCES geo.territories(id),
          organization_id uuid REFERENCES identity.organizations(id),
          granted_by      uuid REFERENCES identity.users(id),
          granted_at      timestamptz NOT NULL,
          revoked_at      timestamptz,
          CHECK (role_code <> 'ADMIN' OR (territory_id IS NULL AND organization_id IS NULL)),
          CHECK (role_code <> 'MODERATOR' OR territory_id IS NOT NULL),
          CHECK (role_code <> 'ORG_OPERATOR' OR organization_id IS NOT NULL)
        )
    """)
    op.execute(
        "CREATE INDEX ix_user_roles_active ON identity.user_roles (user_id)"
        " WHERE revoked_at IS NULL"
    )
    op.execute("""
        CREATE TABLE identity.sessions (
          id              uuid PRIMARY KEY,
          user_id         uuid NOT NULL REFERENCES identity.users(id),
          token_hash      bytea NOT NULL UNIQUE,
          csrf_token_hash bytea NOT NULL,
          created_at      timestamptz NOT NULL,
          last_seen_at    timestamptz NOT NULL,
          expires_at      timestamptz NOT NULL,
          revoked_at      timestamptz,
          ip_hash         bytea,
          user_agent      text
        )
    """)
    op.execute(
        "CREATE INDEX ix_sessions_user_active ON identity.sessions (user_id)"
        " WHERE revoked_at IS NULL"
    )

    op.execute("GRANT USAGE ON SCHEMA identity TO ecovision_app")
    # El catálogo de roles solo cambia por migración.
    op.execute("REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON identity.roles FROM ecovision_app")


def downgrade() -> None:
    op.execute("DROP SCHEMA identity CASCADE")
