"""Lecturas del panel de puntos críticos. Las de otros módulos (reportes vinculados,
intervenciones) llegan ya traducidas por el composition root."""

from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from ecovision.modules.monitoring.domain.model import CriticalPointStatus


@dataclass(frozen=True, slots=True)
class PointSummary:
    id: UUID
    public_code: str
    status: CriticalPointStatus
    recurrence_count: int
    neighborhood: str
    opened_at: datetime
    last_status_change_at: datetime
    cleanup_signals: int  # RN-13: "parece limpio" desde el último cambio de estado


@dataclass(frozen=True, slots=True)
class PointHistoryEntry:
    from_status: CriticalPointStatus | None
    to_status: CriticalPointStatus
    actor_type: str
    reason_code: str | None
    at: datetime


@dataclass(frozen=True, slots=True)
class Verification:
    id: UUID
    decision: str
    intervention_id: UUID | None
    evidence: tuple[UUID, ...]
    notes: str | None
    verified_at: datetime


@dataclass(frozen=True, slots=True)
class PointDetail:
    id: UUID
    public_code: str
    status: CriticalPointStatus
    version: int
    recurrence_count: int
    territory_id: UUID
    neighborhood: str
    lat: float
    lon: float
    opened_at: datetime
    resolved_at: datetime | None
    history: tuple[PointHistoryEntry, ...]
    verifications: tuple[Verification, ...]


@dataclass(frozen=True, slots=True)
class LinkedReport:
    id: UUID
    public_code: str
    submitted_at: datetime


@dataclass(frozen=True, slots=True)
class PointPhoto:
    media_id: UUID
    phase: str
    moderation_status: str


@dataclass(frozen=True, slots=True)
class PointIntervention:
    id: UUID
    status: str
    organization_id: UUID | None
    responsible_name: str | None
    planned_date: date | None
    started_at: datetime | None
    completed_at: datetime | None
    observations: str | None
    version: int
    photos: tuple[PointPhoto, ...]


@dataclass(frozen=True, slots=True)
class PointAdminDetail:
    point: PointDetail
    reports: tuple[LinkedReport, ...]
    interventions: tuple[PointIntervention, ...]


@dataclass(frozen=True, slots=True)
class PublicPoint:
    id: UUID
    public_code: str
    status: CriticalPointStatus
    recurrence_count: int
    lat: float
    lon: float
    neighborhood: str
    updated_at: datetime
    distance_m: float | None


@dataclass(frozen=True, slots=True)
class PublicPointDetail:
    id: UUID
    public_code: str
    status: CriticalPointStatus
    recurrence_count: int
    opened_at: datetime
    lat: float
    lon: float
    neighborhood: str
    commune: str
    history: tuple[tuple[CriticalPointStatus, str | None, datetime], ...]
