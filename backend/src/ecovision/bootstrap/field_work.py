"""Cableado del trabajo de campo: puntos críticos (monitoring) e intervenciones, con RBAC
territorial (RN-20) y una transacción por operación."""

from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import Connection, Engine

from ecovision.bootstrap.rbac import require_in_territory, territory_scope
from ecovision.bootstrap.reports import PrivatePhotoStore
from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.modules.identity.application.use_cases import AuthenticatedSession
from ecovision.modules.identity.domain.model import Forbidden, Permission
from ecovision.modules.interventions.application.use_cases import (
    AddInterventionPhoto,
    ChangeInterventionStatus,
    InterventionState,
    RegisterIntervention,
)
from ecovision.modules.interventions.domain.model import (
    InterventionAction,
    InterventionNotFound,
    InterventionStatus,
    Phase,
)
from ecovision.modules.interventions.infrastructure.postgres import (
    PostgresInterventionRepository,
)
from ecovision.modules.monitoring.application.use_cases import (
    ApplyPointEvent,
    CriticalPointNotFound,
    PointState,
    VerifyCleanup,
)
from ecovision.modules.monitoring.application.views import (
    LinkedReport,
    PointAdminDetail,
    PointIntervention,
    PointPhoto,
    PointSummary,
)
from ecovision.modules.monitoring.domain.model import (
    CleanupDecision,
    CriticalPointEvent,
    CriticalPointStatus,
)
from ecovision.modules.monitoring.infrastructure.postgres import PostgresCriticalPointRepository
from ecovision.modules.reports.infrastructure.postgres import PostgresReportRepository
from ecovision.shared.infrastructure.audit_sql import SqlAuditLog
from ecovision.shared.infrastructure.s3_storage import S3Storage
from ecovision.shared.kernel import Clock, SystemClock


@dataclass
class MonitoringGate:
    """Adaptador del puerto `PointGate` de interventions sobre monitoring."""

    conn: Connection
    clock: Clock

    def status_of(self, point_id: UUID) -> str | None:
        point = PostgresCriticalPointRepository(self.conn).get_for_update(point_id)
        return point.status.value if point else None

    def _apply(self, point_id: UUID, event: CriticalPointEvent, actor_id: UUID) -> None:
        ApplyPointEvent(PostgresCriticalPointRepository(self.conn), self.clock).execute(
            point_id, event, actor_id=actor_id, reason_code=event.value
        )

    def start_cleanup(self, point_id: UUID, actor_id: UUID) -> None:
        self._apply(point_id, CriticalPointEvent.START_INTERVENTION, actor_id)

    def finish_cleanup(self, point_id: UUID, actor_id: UUID) -> None:
        self._apply(point_id, CriticalPointEvent.COMPLETE_INTERVENTION, actor_id)

    def cancel_cleanup(self, point_id: UUID, actor_id: UUID) -> None:
        self._apply(point_id, CriticalPointEvent.CANCEL_INTERVENTION, actor_id)


def _point_territory(conn: Connection, point_id: UUID) -> UUID:
    territory = PostgresCriticalPointRepository(conn).territory_of(point_id)
    if territory is None:
        raise CriticalPointNotFound("No existe ese punto crítico")
    return territory


@dataclass
class SqlFieldWorkGateway:
    engine: Engine
    storage: S3Storage
    bucket: str
    clock: Clock = SystemClock()

    def actor_id(self, session: AuthenticatedSession) -> UUID:
        return session.principal.user_id

    # --- Puntos críticos ----------------------------------------------------------------------

    def list_points(
        self,
        session: AuthenticatedSession,
        statuses: list[CriticalPointStatus],
        before: tuple[datetime, UUID] | None,
        limit: int,
    ) -> list[PointSummary]:
        with self.engine.connect() as conn:
            territories = territory_scope(conn, session, Permission.CP_READ)
            return PostgresCriticalPointRepository(conn).admin_list(
                statuses, territories, before, limit
            )

    def point_detail(self, session: AuthenticatedSession, point_id: UUID) -> PointAdminDetail:
        with self.engine.connect() as conn:
            point = PostgresCriticalPointRepository(conn).admin_detail(point_id)
            if point is None:
                raise CriticalPointNotFound("No existe ese punto crítico")
            require_in_territory(conn, session, Permission.CP_READ, point.territory_id)
            reports = PostgresReportRepository(conn).linked_to_point(point_id)
            interventions = PostgresInterventionRepository(conn).for_point(point_id)
        return PointAdminDetail(
            point,
            tuple(LinkedReport(*r) for r in reports),
            tuple(
                PointIntervention(
                    i.id,
                    i.status.value,
                    i.organization_id,
                    i.responsible_name,
                    i.planned_date,
                    i.started_at,
                    i.completed_at,
                    i.observations,
                    i.version,
                    tuple(
                        PointPhoto(p.media_id, p.phase.value, p.moderation_status) for p in i.photos
                    ),
                )
                for i in interventions
            ),
        )

    def verify_cleanup(
        self,
        session: AuthenticatedSession,
        point_id: UUID,
        decision: CleanupDecision,
        *,
        evidence: list[UUID],
        intervention_id: UUID | None,
        notes: str | None,
        expected_version: int,
    ) -> PointState:
        with self.engine.begin() as conn:
            territory = _point_territory(conn, point_id)
            require_in_territory(conn, session, Permission.CP_VERIFY, territory)
            return VerifyCleanup(
                PostgresCriticalPointRepository(conn),
                PostgresInterventionRepository(conn),
                SqlAuditLog(conn),
                self.clock,
            ).execute(
                point_id,
                decision,
                evidence=evidence,
                intervention_id=intervention_id,
                notes=notes,
                actor_id=session.principal.user_id,
                expected_version=expected_version,
            )

    # --- Intervenciones (RN-18..20) -----------------------------------------------------------

    def register_intervention(
        self,
        session: AuthenticatedSession,
        *,
        point_id: UUID,
        organization_id: UUID | None,
        responsible_name: str | None,
        planned_date: date | None,
        observations: str | None,
    ) -> UUID:
        with self.engine.begin() as conn:
            territory = _point_territory(conn, point_id)
            # RN-20: el operador, solo para su organización; moderador o admin, por territorio.
            require_in_territory(
                conn, session, Permission.INTERVENTION_MANAGE, territory, organization_id
            )
            return RegisterIntervention(
                PostgresInterventionRepository(conn),
                MonitoringGate(conn, self.clock),
                SqlAuditLog(conn),
                self.clock,
            ).execute(
                point_id=point_id,
                organization_id=organization_id,
                responsible_name=responsible_name,
                planned_date=planned_date,
                observations=observations,
                actor_id=session.principal.user_id,
            )

    def _authorized(
        self, conn: Connection, session: AuthenticatedSession, intervention_id: UUID
    ) -> InterventionState:
        repo = PostgresInterventionRepository(conn)
        state = repo.get_for_update(intervention_id)
        territory = repo.territory_of(intervention_id)
        if state is None or territory is None:
            raise InterventionNotFound("No existe esa intervención")
        require_in_territory(
            conn, session, Permission.INTERVENTION_MANAGE, territory, state.organization_id
        )
        return state

    def change_intervention(
        self,
        session: AuthenticatedSession,
        intervention_id: UUID,
        action: InterventionAction,
        *,
        observations: str | None = None,
        reason: str | None = None,
    ) -> tuple[InterventionStatus, int]:
        with self.engine.begin() as conn:
            state = self._authorized(conn, session, intervention_id)
            return ChangeInterventionStatus(
                PostgresInterventionRepository(conn),
                MonitoringGate(conn, self.clock),
                SqlAuditLog(conn),
                self.clock,
            ).execute(
                state,
                action,
                actor_id=session.principal.user_id,
                observations=observations,
                reason=reason,
            )

    def add_intervention_photo(
        self, session: AuthenticatedSession, intervention_id: UUID, raw: bytes, phase: Phase
    ) -> UUID:
        with self.engine.begin() as conn:
            state = self._authorized(conn, session, intervention_id)
            return AddInterventionPhoto(
                PostgresInterventionRepository(conn),
                PrivatePhotoStore(conn, self.storage, self.bucket, self.clock),
                SqlAuditLog(conn),
                self.clock,
            ).execute(state, raw, phase, actor_id=session.principal.user_id)

    def intervention_photo(
        self, session: AuthenticatedSession, intervention_id: UUID, media_id: UUID
    ) -> tuple[bytes, str]:
        with self.engine.connect() as conn:
            repo = PostgresInterventionRepository(conn)
            state = repo.get_for_update(intervention_id)
            territory = repo.territory_of(intervention_id)
            if state is None or territory is None:
                raise InterventionNotFound("No existe esa intervención")
            # La ve quien puede leer el punto (verificación) o el operador de su organización.
            path = PostgisTerritoryRepository(conn).ancestor_ids(territory)
            p = session.principal
            if not (
                p.can(Permission.CP_READ, path)
                or p.can(Permission.INTERVENTION_READ, path, state.organization_id)
            ):
                raise Forbidden("No tienes permiso para ver esta foto")
            photo = repo.photo(intervention_id, media_id)
        if photo is None:
            raise InterventionNotFound("No existe esa foto en esta intervención")
        return self.storage.get(photo.bucket, photo.object_key), photo.mime_type
