from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine

from ecovision.shared.infrastructure.config import get_settings

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Las migraciones se revisan a mano; autogenerate solo como borrador (DATABASE_DESIGN §7).
target_metadata = None


def run_migrations_online() -> None:
    url = get_settings().migrator_database_url
    if url is None:
        raise RuntimeError("MIGRATOR_DATABASE_URL es obligatorio para ejecutar migraciones")
    engine = create_engine(url.get_secret_value())
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table_schema="alembic",  # creado por infra/db/init, sin acceso para la app
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    raise RuntimeError("El modo offline no está soportado")
run_migrations_online()
