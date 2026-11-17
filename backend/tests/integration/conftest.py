from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine

from ecovision.shared.infrastructure.config import get_settings
from ecovision.shared.infrastructure.db import make_engine

pytestmark = pytest.mark.integration


@pytest.fixture(scope="session")
def migrated() -> None:
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(scope="session")
def app_engine(migrated: None) -> Iterator[Engine]:
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield engine
    engine.dispose()
