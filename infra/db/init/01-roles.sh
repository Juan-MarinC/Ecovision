#!/usr/bin/env bash
# Crea extensiones y roles con mínimo privilegio (DATABASE_DESIGN §7).
# Lo ejecuta la imagen de PostgreSQL al inicializar el volumen, y CI contra el servicio de base de datos.
# Requiere: POSTGRES_USER, POSTGRES_DB, DB_MIGRATOR_PASSWORD, DB_APP_PASSWORD.
set -euo pipefail

: "${DB_MIGRATOR_PASSWORD:?DB_MIGRATOR_PASSWORD es obligatorio}"
: "${DB_APP_PASSWORD:?DB_APP_PASSWORD es obligatorio}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -v migrator_pw="$DB_MIGRATOR_PASSWORD" -v app_pw="$DB_APP_PASSWORD" -v db="$POSTGRES_DB" <<'SQL'
-- postgis y citext no son extensiones "trusted": las crea el superusuario.
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS citext;

CREATE ROLE ecovision_migrator LOGIN PASSWORD :'migrator_pw';
CREATE ROLE ecovision_app LOGIN PASSWORD :'app_pw';

GRANT CONNECT ON DATABASE :"db" TO ecovision_migrator, ecovision_app;
GRANT CREATE ON DATABASE :"db" TO ecovision_migrator;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

-- Tabla de versiones de Alembic en un schema propio del migrador: la aplicación no lo ve.
CREATE SCHEMA alembic AUTHORIZATION ecovision_migrator;

-- Lo que cree el migrador será usable por la aplicación (DML). Las migraciones restringen casos
-- concretos, como audit.audit_log (append-only).
ALTER DEFAULT PRIVILEGES FOR ROLE ecovision_migrator
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO ecovision_app;
ALTER DEFAULT PRIVILEGES FOR ROLE ecovision_migrator
  GRANT USAGE, SELECT ON SEQUENCES TO ecovision_app;
SQL
