from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID

from ecovision.modules.reports.domain.model import (
    LocationSource,
    PublicStatus,
    ReportStatus,
    SpecialSubtype,
)


@dataclass(frozen=True, slots=True)
class Category:
    code: str
    name: str
    help: str
    icon: str
    special: bool
    safety_warning: str | None
    emergency_notice: str | None


@dataclass(frozen=True, slots=True)
class LocatedPlace:
    """Lo que reports necesita del módulo geospatial (lo adapta el composition root)."""

    territory_id: UUID
    neighborhood: str
    commune: str
    reporting_enabled: bool
    public_lat: float
    public_lon: float


@dataclass(frozen=True, slots=True)
class NewReport:
    id: UUID
    public_code: str
    category_code: str
    special_subtype: SpecialSubtype | None
    description: str | None
    lat: float
    lon: float
    location_source: LocationSource
    location_accuracy_m: float | None
    place: LocatedPlace
    reporter_token_hash: bytes
    device_hash: bytes | None
    ip_hash: bytes | None
    ai_training_consent: bool
    photo_media_id: UUID
    submitted_at: datetime


@dataclass(frozen=True, slots=True)
class ReporterView:
    id: UUID
    status: ReportStatus
    reporter_token_hash: bytes
    photo_count: int


@dataclass(frozen=True, slots=True)
class HistoryEntry:
    status: ReportStatus
    at: datetime


@dataclass(frozen=True, slots=True)
class CommunitySummary:
    """Aportes de vecinos (RN-13: informan, nunca cambian el estado)."""

    still_present: int
    appears_clean: int
    last_at: datetime | None


@dataclass(frozen=True, slots=True)
class PublicReportRecord:
    public_code: str
    category_name: str
    status: ReportStatus
    submitted_at: datetime
    neighborhood: str
    commune: str
    public_lat: float
    public_lon: float
    info_request: str | None
    history: tuple[HistoryEntry, ...]
    critical_point_id: UUID | None = None
    merged_into: str | None = None
    # Un reporte aceptado muestra el estado de su lugar (§3.4); lo completa el composition root.
    point_code: str | None = None
    point_status: PublicStatus | None = None
    report_id: UUID | None = None
    photo_urls: tuple[str, ...] = ()  # solo aprobadas y solo si el reporte fue aceptado
    community: CommunitySummary | None = None


@dataclass(frozen=True, slots=True)
class IdempotentResult:
    request_hash: bytes
    report_id: UUID


class CategoryCatalog(Protocol):
    def active(self) -> list[Category]: ...


class TerritoryLocator(Protocol):
    def locate(self, lat: float, lon: float) -> LocatedPlace: ...


class PhotoStore(Protocol):
    def store(self, raw: bytes) -> UUID: ...


class ReportRepository(Protocol):
    def code_exists(self, public_code: str) -> bool: ...

    def add(self, report: NewReport) -> None: ...

    def public_view(self, public_code: str) -> PublicReportRecord | None: ...

    def reporter_view(self, public_code: str) -> ReporterView | None: ...

    def add_reporter_photo(
        self, report_id: UUID, media_id: UUID, reopen: bool, now: datetime
    ) -> None:
        """`reopen`: el reporte estaba en NEEDS_INFO y vuelve a UNDER_REVIEW (RN-08)."""
        ...

    def code_of(self, report_id: UUID) -> str: ...


class IdempotencyStore(Protocol):
    def get(self, scope: str, key: UUID) -> IdempotentResult | None: ...

    def save(
        self, scope: str, key: UUID, request_hash: bytes, report_id: UUID, now: datetime
    ) -> None: ...


# --- Moderación -------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ModerationView:
    id: UUID
    public_code: str
    status: ReportStatus
    version: int
    territory_id: UUID
    lat: float
    lon: float
    public_lat: float
    public_lon: float


@dataclass(frozen=True, slots=True)
class DecisionRecord:
    report_id: UUID
    expected_version: int
    from_status: ReportStatus
    to_status: ReportStatus
    critical_point_id: UUID | None
    duplicate_of: UUID | None
    info_message: str | None
    reason_code: str | None
    actor_id: UUID
    now: datetime


class ModerationRepository(Protocol):
    def moderation_view(self, report_id: UUID) -> ModerationView | None: ...

    def duplicate_root(self, report_id: UUID) -> tuple[UUID, ReportStatus] | None:
        """Sigue la cadena de duplicados hasta el reporte original (RN-07)."""
        ...

    def apply_decision(self, record: DecisionRecord) -> int:
        """Devuelve la nueva versión; lanza VersionConflict si otro moderador se adelantó."""
        ...


class CriticalPoints(Protocol):
    """Lo que la moderación necesita de monitoring (lo adapta el composition root)."""

    def open(self, view: ModerationView, actor_id: UUID) -> UUID: ...

    def link(self, point_id: UUID) -> None: ...

    def reopen(self, point_id: UUID, actor_id: UUID) -> None: ...


@dataclass(frozen=True, slots=True)
class AdminReportSummary:
    id: UUID
    public_code: str
    category_name: str
    status: ReportStatus
    submitted_at: datetime
    neighborhood: str
    photo_count: int
    special: bool  # RN-29: va primero en la cola


@dataclass(frozen=True, slots=True)
class AdminPhoto:
    media_id: UUID
    bucket: str
    object_key: str
    mime_type: str
    moderation_status: str


@dataclass(frozen=True, slots=True)
class AdminHistoryEntry:
    from_status: ReportStatus | None
    to_status: ReportStatus
    actor_type: str
    reason_code: str | None
    at: datetime


@dataclass(frozen=True, slots=True)
class AdminReport:
    id: UUID
    public_code: str
    category_code: str
    category_name: str
    special_subtype: str | None
    description: str | None
    status: ReportStatus
    version: int
    submitted_at: datetime
    territory_id: UUID
    neighborhood: str
    lat: float
    lon: float
    location_source: str
    location_accuracy_m: float | None
    critical_point_id: UUID | None
    duplicate_of_code: str | None
    info_request: str | None
    photos: tuple[AdminPhoto, ...]
    history: tuple[AdminHistoryEntry, ...]


@dataclass(frozen=True, slots=True)
class NearbyReport:
    id: UUID
    public_code: str
    status: ReportStatus
    submitted_at: datetime
    distance_m: float


@dataclass(frozen=True, slots=True)
class NearbyPointView:
    id: UUID
    public_code: str
    status: str
    distance_m: float


@dataclass(frozen=True, slots=True)
class ModerationDetail:
    report: AdminReport
    nearby_reports: tuple[NearbyReport, ...]
    nearby_points: tuple[NearbyPointView, ...]
    # Sugerencia automática por foto (modo sombra). La añade el composition root desde detection.
    photo_analyses: Mapping[UUID, Mapping[str, Any]] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class PublicPending:
    """Reporte aún sin decidir, tal como se publica (ubicación aproximada, sin fotos)."""

    public_code: str
    category_code: str
    category_name: str
    lat: float
    lon: float
    neighborhood: str
    updated_at: datetime
    distance_m: float | None
