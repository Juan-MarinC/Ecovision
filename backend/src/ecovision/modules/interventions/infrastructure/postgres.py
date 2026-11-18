from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.modules.interventions.application.use_cases import (
    InterventionPhoto,
    InterventionState,
    InterventionView,
    NewIntervention,
    PublicIntervention,
)
from ecovision.modules.interventions.domain.model import InterventionStatus, Phase


class PostgresInterventionRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def organization_active(self, organization_id: UUID) -> bool:
        return bool(
            self._conn.execute(
                text("""SELECT EXISTS (SELECT 1 FROM identity.organizations
                                       WHERE id = :id AND status = 'ACTIVE')"""),
                {"id": organization_id},
            ).scalar_one()
        )

    def add(self, new: NewIntervention) -> None:
        self._conn.execute(
            text("""INSERT INTO interventions.interventions
                      (id, critical_point_id, organization_id, responsible_name, status,
                       planned_date, observations, created_by, created_at)
                    VALUES (:id, :cp, :org, :name, 'PLANNED', :planned, :obs, :by, :at)"""),
            {
                "id": new.id,
                "cp": new.critical_point_id,
                "org": new.organization_id,
                "name": new.responsible_name,
                "planned": new.planned_date,
                "obs": new.observations,
                "by": new.created_by,
                "at": new.created_at,
            },
        )
        self._history(new.id, None, InterventionStatus.PLANNED, new.created_at, new.created_by)

    def get_for_update(self, intervention_id: UUID) -> InterventionState | None:
        row = self._conn.execute(
            text("""SELECT id, critical_point_id, organization_id, status, version
                    FROM interventions.interventions WHERE id = :id FOR UPDATE"""),
            {"id": intervention_id},
        ).one_or_none()
        if row is None:
            return None
        return InterventionState(
            row.id,
            row.critical_point_id,
            row.organization_id,
            InterventionStatus(row.status),
            row.version,
        )

    def change_status(
        self,
        *,
        state: InterventionState,
        to_status: InterventionStatus,
        now: datetime,
        actor_id: UUID,
        reason: str | None,
        observations: str | None,
    ) -> int:
        # La fila ya está bloqueada (get_for_update): no hace falta comparar la versión.
        version = self._conn.execute(
            text("""UPDATE interventions.interventions
                    SET status = :to,
                        started_at = CASE WHEN :to = 'IN_PROGRESS' THEN :now ELSE started_at END,
                        completed_at = CASE WHEN :to = 'COMPLETED' THEN :now
                                            ELSE completed_at END,
                        observations = COALESCE(:obs, observations),
                        version = version + 1
                    WHERE id = :id RETURNING version"""),
            {"to": to_status.value, "now": now, "obs": observations, "id": state.id},
        ).scalar_one()
        self._history(state.id, state.status, to_status, now, actor_id, reason)
        return int(version)

    def others_in_progress(self, point_id: UUID, exclude: UUID) -> int:
        return int(
            self._conn.execute(
                text("""SELECT count(*) FROM interventions.interventions
                        WHERE critical_point_id = :cp AND id <> :ex
                          AND status = 'IN_PROGRESS'"""),
                {"cp": point_id, "ex": exclude},
            ).scalar_one()
        )

    def photo_count(self, intervention_id: UUID) -> tuple[int, int]:
        row = self._conn.execute(
            text("""SELECT count(*) AS total, count(*) FILTER (WHERE phase = 'AFTER') AS after
                    FROM interventions.intervention_media WHERE intervention_id = :id"""),
            {"id": intervention_id},
        ).one()
        return int(row.total), int(row.after)

    def add_photo(self, intervention_id: UUID, media_id: UUID, phase: Phase, now: datetime) -> None:
        self._conn.execute(
            text("""INSERT INTO interventions.intervention_media
                      (intervention_id, media_id, phase, added_at)
                    VALUES (:i, :m, :p, :now)"""),
            {"i": intervention_id, "m": media_id, "p": phase.value, "now": now},
        )

    # --- Lecturas ---------------------------------------------------------------------------

    def territory_of(self, intervention_id: UUID) -> UUID | None:
        return self._conn.execute(
            text("""SELECT p.territory_id FROM interventions.interventions i
                    JOIN monitoring.critical_points p ON p.id = i.critical_point_id
                    WHERE i.id = :id"""),
            {"id": intervention_id},
        ).scalar_one_or_none()

    def for_point(self, point_id: UUID) -> list[InterventionView]:
        rows = self._conn.execute(
            text("""SELECT id, status, organization_id, responsible_name, planned_date,
                           started_at, completed_at, observations, version
                    FROM interventions.interventions WHERE critical_point_id = :cp
                    ORDER BY created_at, id"""),
            {"cp": point_id},
        ).all()
        photos = self._photos([r.id for r in rows])
        return [
            InterventionView(
                r.id,
                InterventionStatus(r.status),
                r.organization_id,
                r.responsible_name,
                r.planned_date,
                r.started_at,
                r.completed_at,
                r.observations,
                r.version,
                tuple(p for i, p in photos if i == r.id),
            )
            for r in rows
        ]

    def after_photo_ids(self, point_id: UUID) -> set[UUID]:
        """Fotos AFTER de las intervenciones del punto: la evidencia válida para RN-12."""
        return set(
            self._conn.execute(
                text("""SELECT m.media_id FROM interventions.intervention_media m
                        JOIN interventions.interventions i ON i.id = m.intervention_id
                        WHERE i.critical_point_id = :cp AND m.phase = 'AFTER'"""),
                {"cp": point_id},
            ).scalars()
        )

    def point_of(self, intervention_id: UUID) -> UUID | None:
        return self._conn.execute(
            text("SELECT critical_point_id FROM interventions.interventions WHERE id = :id"),
            {"id": intervention_id},
        ).scalar_one_or_none()

    def photo(self, intervention_id: UUID, media_id: UUID) -> InterventionPhoto | None:
        found = [p for _, p in self._photos([intervention_id]) if p.media_id == media_id]
        return found[0] if found else None

    def public_for_point(self, point_id: UUID) -> list[PublicIntervention]:
        """Nunca el nombre de un responsable: puede ser una persona. Las canceladas no se
        publican. Las fotos son los originales; el composition root solo publica las aprobadas."""
        rows = self._conn.execute(
            text("""SELECT i.id, i.status, i.started_at, i.completed_at, o.name
                    FROM interventions.interventions i
                    LEFT JOIN identity.organizations o ON o.id = i.organization_id
                    WHERE i.critical_point_id = :cp AND i.status <> 'CANCELLED'
                    ORDER BY i.created_at, i.id"""),
            {"cp": point_id},
        ).all()
        photos = self._photos([r.id for r in rows])
        return [
            PublicIntervention(
                InterventionStatus(r.status),
                r.started_at,
                r.completed_at,
                r.name,
                tuple((p.media_id, p.phase) for i, p in photos if i == r.id),
            )
            for r in rows
        ]

    def territory_of_media(self, media_id: UUID) -> UUID | None:
        return self._conn.execute(
            text("""SELECT p.territory_id FROM interventions.intervention_media m
                    JOIN interventions.interventions i ON i.id = m.intervention_id
                    JOIN monitoring.critical_points p ON p.id = i.critical_point_id
                    WHERE m.media_id = :m"""),
            {"m": media_id},
        ).scalar_one_or_none()

    def _photos(self, ids: list[UUID]) -> list[tuple[UUID, InterventionPhoto]]:
        rows = self._conn.execute(
            text("""SELECT m.intervention_id, m.media_id, m.phase, o.bucket, o.object_key,
                           o.mime_type, o.moderation_status
                    FROM interventions.intervention_media m
                    JOIN media.media_objects o ON o.id = m.media_id
                    WHERE m.intervention_id = ANY(:ids) ORDER BY m.added_at"""),
            {"ids": ids},
        ).all()
        return [
            (
                r.intervention_id,
                InterventionPhoto(
                    r.media_id,
                    Phase(r.phase),
                    r.bucket,
                    r.object_key,
                    r.mime_type,
                    r.moderation_status,
                ),
            )
            for r in rows
        ]

    def _history(
        self,
        intervention_id: UUID,
        from_status: InterventionStatus | None,
        to_status: InterventionStatus,
        now: datetime,
        actor_id: UUID,
        reason: str | None = None,
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO interventions.intervention_status_history
                      (intervention_id, from_status, to_status, actor_type, actor_id,
                       reason_code, occurred_at)
                    VALUES (:i, :f, :t, 'STAFF', :actor, :reason, :now)"""),
            {
                "i": intervention_id,
                "f": from_status.value if from_status else None,
                "t": to_status.value,
                "actor": actor_id,
                "reason": reason,
                "now": now,
            },
        )
