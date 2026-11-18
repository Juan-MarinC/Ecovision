from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from ecovision.modules.reports.domain.model import LocationSource, ReportStatus, SpecialSubtype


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
