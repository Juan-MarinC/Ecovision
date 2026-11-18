"""Cableado de analytics con el alcance territorial del panel."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, Engine

from ecovision.bootstrap.rbac import require_in_territory, territory_scope
from ecovision.modules.analytics.domain.model import RecentReport
from ecovision.modules.analytics.infrastructure.postgres import AnalyticsReader
from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.modules.identity.application.use_cases import AuthenticatedSession
from ecovision.modules.identity.domain.model import Permission
from ecovision.shared.kernel import Clock, SystemClock


def _within(conn: Connection, territory_id: UUID | None) -> list[UUID] | None:
    return PostgisTerritoryRepository(conn).descendant_ids([territory_id]) if territory_id else None


@dataclass
class SqlAnalyticsGateway:
    engine: Engine
    clock: Clock = SystemClock()

    def summary(self, territory_id: UUID | None) -> tuple[dict[str, int], datetime]:
        now = self.clock.now()
        with self.engine.connect() as conn:
            return AnalyticsReader(conn).counts(_within(conn, territory_id), now), now

    def dashboard(
        self, session: AuthenticatedSession, territory_id: UUID | None
    ) -> tuple[dict[str, int], list[RecentReport], datetime]:
        now = self.clock.now()
        with self.engine.connect() as conn:
            if territory_id is None:
                territories = territory_scope(conn, session, Permission.ANALYTICS_READ)
            else:
                require_in_territory(conn, session, Permission.ANALYTICS_READ, territory_id)
                territories = _within(conn, territory_id)
            reader = AnalyticsReader(conn)
            return reader.counts(territories, now), reader.recent_reports(territories, 10), now
