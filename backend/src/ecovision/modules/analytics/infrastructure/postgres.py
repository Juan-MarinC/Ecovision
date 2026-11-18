"""Solo lee las vistas del schema analytics (migración 0010), nunca las tablas de los módulos."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.modules.analytics.domain.model import (
    ACTIVE_POINTS,
    INTERVENTIONS_IN_PROGRESS,
    LAST_WEEK,
    PENDING_REPORTS,
    RECENT,
    RECOVERED_PLACES,
    REPORTS_LAST_WEEK,
    REPORTS_RECEIVED,
    RecentReport,
)

_IN_SCOPE = "(CAST(:t AS uuid[]) IS NULL OR territory_id = ANY(CAST(:t AS uuid[])))"


class AnalyticsReader:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def counts(self, territory_ids: list[UUID] | None, now: datetime) -> dict[str, int]:
        """`territory_ids=None` = sin filtro. Una sola consulta: cifras coherentes entre sí."""
        row = self._conn.execute(
            text(f"""SELECT
                (SELECT count(*) FROM analytics.v_report_facts
                  WHERE {_IN_SCOPE} AND submitted_at >= :recent) AS received,
                (SELECT count(*) FROM analytics.v_report_facts
                  WHERE {_IN_SCOPE} AND submitted_at >= :week) AS last_week,
                (SELECT count(*) FROM analytics.v_report_facts
                  WHERE {_IN_SCOPE}
                    AND status IN ('RECEIVED','UNDER_REVIEW','NEEDS_INFO')) AS pending,
                (SELECT count(*) FROM analytics.v_critical_point_facts
                  WHERE {_IN_SCOPE} AND status <> 'RESOLVED') AS active,
                (SELECT count(*) FROM analytics.v_critical_point_facts
                  WHERE {_IN_SCOPE} AND resolved_at >= :recent) AS recovered,
                (SELECT count(*) FROM analytics.v_intervention_facts
                  WHERE {_IN_SCOPE} AND status = 'IN_PROGRESS') AS in_progress"""),  # noqa: S608 - fragmento fijo
            {"t": territory_ids, "recent": now - RECENT, "week": now - LAST_WEEK},
        ).one()
        return {
            REPORTS_RECEIVED.code: row.received,
            REPORTS_LAST_WEEK.code: row.last_week,
            PENDING_REPORTS.code: row.pending,
            ACTIVE_POINTS.code: row.active,
            RECOVERED_PLACES.code: row.recovered,
            INTERVENTIONS_IN_PROGRESS.code: row.in_progress,
        }

    def recent_reports(self, territory_ids: list[UUID] | None, limit: int) -> list[RecentReport]:
        rows = self._conn.execute(
            text(f"""SELECT public_code, category_code, status, submitted_at
                     FROM analytics.v_report_facts WHERE {_IN_SCOPE}
                     ORDER BY submitted_at DESC, id DESC LIMIT :limit"""),  # noqa: S608 - fijo
            {"t": territory_ids, "limit": limit},
        ).all()
        return [
            RecentReport(r.public_code, r.category_code, r.status, r.submitted_at) for r in rows
        ]
