"""Cableado de la moderación: une reports, monitoring, geospatial e identity (RBAC territorial)
en una sola transacción por decisión."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import Connection, Engine

from ecovision.bootstrap.rbac import require_in_territory, territory_scope
from ecovision.modules.detection.infrastructure.postgres import SqlAnalysisRepository
from ecovision.modules.identity.application.use_cases import AuthenticatedSession
from ecovision.modules.identity.domain.model import Permission
from ecovision.modules.monitoring.application.use_cases import (
    ApplyPointEvent,
    EnsureLinkable,
    OpenCriticalPoint,
)
from ecovision.modules.monitoring.domain.model import CriticalPointEvent
from ecovision.modules.monitoring.infrastructure.postgres import PostgresCriticalPointRepository
from ecovision.modules.reports.application.ports import (
    AdminReportSummary,
    ModerationDetail,
    ModerationView,
    NearbyPointView,
)
from ecovision.modules.reports.application.use_cases import DecideReport, DecisionCommand
from ecovision.modules.reports.domain.model import (
    DUPLICATE_RADIUS_M,
    DUPLICATE_WINDOW_DAYS,
    ReportNotFound,
    ReportStatus,
)
from ecovision.modules.reports.infrastructure.postgres import PostgresReportRepository
from ecovision.shared.infrastructure.audit_sql import SqlAuditLog
from ecovision.shared.infrastructure.s3_storage import S3Storage
from ecovision.shared.kernel import Clock, SystemClock


@dataclass
class MonitoringPoints:
    """Adaptador del puerto `CriticalPoints` de reports sobre los casos de uso de monitoring."""

    conn: Connection
    clock: Clock

    def open(self, view: ModerationView, actor_id: UUID) -> UUID:
        return OpenCriticalPoint(PostgresCriticalPointRepository(self.conn), self.clock).execute(
            lat=view.lat,
            lon=view.lon,
            public_lat=view.public_lat,
            public_lon=view.public_lon,
            territory_id=view.territory_id,
            actor_id=actor_id,
        )

    def link(self, point_id: UUID) -> None:
        EnsureLinkable(PostgresCriticalPointRepository(self.conn)).execute(point_id)

    def reopen(self, point_id: UUID, actor_id: UUID) -> None:
        ApplyPointEvent(PostgresCriticalPointRepository(self.conn), self.clock).execute(
            point_id, CriticalPointEvent.REOPEN, actor_id=actor_id, reason_code="RECURRENCE"
        )


@dataclass
class SqlModerationGateway:
    engine: Engine
    storage: S3Storage
    clock: Clock = SystemClock()

    def list_reports(
        self,
        session: AuthenticatedSession,
        statuses: list[ReportStatus],
        before: tuple[bool, datetime, UUID] | None,
        limit: int,
    ) -> list[AdminReportSummary]:
        with self.engine.connect() as conn:
            territories = territory_scope(conn, session, Permission.REPORT_READ)
            return PostgresReportRepository(conn).admin_list(statuses, territories, before, limit)

    def report_detail(self, session: AuthenticatedSession, report_id: UUID) -> ModerationDetail:
        with self.engine.connect() as conn:
            reports = PostgresReportRepository(conn)
            report = reports.admin_detail(report_id)
            if report is None:
                raise ReportNotFound("No existe ese reporte")
            require_in_territory(conn, session, Permission.REPORT_READ, report.territory_id)
            since = self.clock.now() - timedelta(days=DUPLICATE_WINDOW_DAYS)
            nearby = reports.nearby_open(
                report.lat, report.lon, DUPLICATE_RADIUS_M, since, report.id
            )
            points = PostgresCriticalPointRepository(conn).nearby(
                report.lat, report.lon, DUPLICATE_RADIUS_M
            )
            return ModerationDetail(
                report,
                tuple(nearby),
                tuple(
                    NearbyPointView(p.id, p.public_code, p.status.value, p.distance_m)
                    for p in points
                ),
                SqlAnalysisRepository(conn).latest_for([p.media_id for p in report.photos]),
            )

    def photo(
        self, session: AuthenticatedSession, report_id: UUID, media_id: UUID
    ) -> tuple[bytes, str]:
        """La foto privada solo sale por la API, a personal autorizado (ADR-0011)."""
        with self.engine.connect() as conn:
            report = PostgresReportRepository(conn).admin_detail(report_id)
            if report is None:
                raise ReportNotFound("No existe ese reporte")
            require_in_territory(conn, session, Permission.REPORT_READ, report.territory_id)
        photo = next((p for p in report.photos if p.media_id == media_id), None)
        if photo is None:
            raise ReportNotFound("No existe esa foto en este reporte")
        return self.storage.get(photo.bucket, photo.object_key), photo.mime_type

    def actor_id(self, session: AuthenticatedSession) -> UUID:
        return session.principal.user_id

    def decide(
        self, session: AuthenticatedSession, cmd: DecisionCommand
    ) -> tuple[ReportStatus, int]:
        with self.engine.begin() as conn:
            reports = PostgresReportRepository(conn)
            view = reports.moderation_view(cmd.report_id)
            if view is None:
                raise ReportNotFound("No existe ese reporte")
            require_in_territory(conn, session, Permission.REPORT_MODERATE, view.territory_id)
            # Las entidades referenciadas en el cuerpo también deben estar en el alcance (IDOR).
            # Si no existen, el caso de uso responde "no existe".
            referenced = (
                PostgresCriticalPointRepository(conn).territory_of(cmd.point_id)
                if cmd.point_id
                else None,
                reports.territory_of(cmd.duplicate_of) if cmd.duplicate_of else None,
            )
            for territory in filter(None, referenced):
                require_in_territory(conn, session, Permission.REPORT_MODERATE, territory)
            return DecideReport(
                reports, MonitoringPoints(conn, self.clock), SqlAuditLog(conn), self.clock
            ).execute(cmd)
