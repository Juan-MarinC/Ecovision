"""Reglas del reporte ciudadano con dobles en memoria (sin BD ni S3)."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from ecovision.modules.reports.application.ports import (
    Category,
    IdempotentResult,
    LocatedPlace,
    NewReport,
    PublicReportRecord,
    ReporterView,
)
from ecovision.modules.reports.application.use_cases import (
    AddReporterPhoto,
    SubmitReport,
    SubmitReportCommand,
    token_hash,
)
from ecovision.modules.reports.domain.model import (
    MAX_PHOTOS,
    CategoryInactive,
    IdempotencyConflict,
    InvalidReport,
    InvalidReporterToken,
    LocationSource,
    OutOfCoverage,
    ReportClosed,
    ReportNotFound,
    ReportStatus,
    SpecialSubtype,
    new_public_code,
    normalize_description,
    normalize_public_code,
    public_status,
    resolve_subtype,
)

NOW = datetime(2026, 11, 17, 12, tzinfo=UTC)


def test_public_codes_are_dictation_friendly_and_tolerant() -> None:
    codes = {new_public_code() for _ in range(200)}
    assert len(codes) == 200
    assert all(c.startswith("EV-") and len(c) == 11 and not set(c[3:]) & set("ILOU") for c in codes)
    assert normalize_public_code(" ev 7k3m 9q2a ") == "EV-7K3M9Q2A"
    assert normalize_public_code("EV-7K3MOQ2A") == "EV-7K3M0Q2A"  # O dictada como 0
    with pytest.raises(ReportNotFound):
        normalize_public_code("EV-123")


def test_description_is_plain_bounded_text() -> None:
    assert normalize_description("  Hay\x00 basura​\nen la esquina  ") == "Hay basura\nen la esquina"
    assert normalize_description("   ") is None
    with pytest.raises(InvalidReport):
        normalize_description("x" * 501)


def test_special_subtype_rules() -> None:
    assert resolve_subtype("SPECIAL_HAZARDOUS", None) is SpecialSubtype.UNKNOWN
    assert resolve_subtype("SPECIAL_HAZARDOUS", SpecialSubtype.TIRES) is SpecialSubtype.TIRES
    assert resolve_subtype("ACCUMULATED_WASTE", None) is None
    with pytest.raises(InvalidReport):
        resolve_subtype("ACCUMULATED_WASTE", SpecialSubtype.TIRES)


@pytest.mark.parametrize(
    "status", [ReportStatus.RECEIVED, ReportStatus.UNDER_REVIEW, ReportStatus.NEEDS_INFO]
)
def test_pending_reports_are_never_shown_as_confirmed(status: ReportStatus) -> None:
    assert public_status(status).code == "PENDING_VERIFICATION"  # RN-31


class Clock:
    def now(self) -> datetime:
        return NOW


class Catalog:
    def active(self) -> list[Category]:
        return [Category("ACCUMULATED_WASTE", "Basura", "", "", False, None, None)]


class Locator:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled

    def locate(self, lat: float, lon: float) -> LocatedPlace:
        return LocatedPlace(uuid4(), "Tejelo", "Castilla", self.enabled, 6.3, -75.5)


class Photos:
    def __init__(self) -> None:
        self.stored = 0

    def store(self, raw: bytes) -> UUID:
        self.stored += 1
        return uuid4()


class Repo:
    def __init__(self) -> None:
        self.added: list[NewReport] = []
        self.view: ReporterView | None = None
        self.reopened: bool | None = None

    def code_exists(self, public_code: str) -> bool:
        return False

    def add(self, report: NewReport) -> None:
        self.added.append(report)

    def code_of(self, report_id: UUID) -> str:
        return next(r.public_code for r in self.added if r.id == report_id)

    def public_view(self, public_code: str) -> PublicReportRecord | None:
        return None

    def reporter_view(self, public_code: str) -> ReporterView | None:
        return self.view

    def add_reporter_photo(
        self, report_id: UUID, media_id: UUID, reopen: bool, now: datetime
    ) -> None:
        self.reopened = reopen


class Idem:
    def __init__(self) -> None:
        self.rows: dict[UUID, IdempotentResult] = {}

    def get(self, scope: str, key: UUID) -> IdempotentResult | None:
        return self.rows.get(key)

    def save(
        self, scope: str, key: UUID, request_hash: bytes, report_id: UUID, now: datetime
    ) -> None:
        self.rows[key] = IdempotentResult(request_hash, report_id)


def command(key: UUID, **changes: object) -> SubmitReportCommand:
    base: dict[str, object] = {
        "idempotency_key": key,
        "category_code": "ACCUMULATED_WASTE",
        "lat": 6.3,
        "lon": -75.5,
        "location_source": LocationSource.GPS,
        "location_accuracy_m": 8.0,
        "description": None,
        "special_subtype": None,
        "ai_training_consent": False,
        "photo": b"jpeg",
        "device_hash": None,
        "ip_hash": None,
    }
    return SubmitReportCommand(**{**base, **changes})  # type: ignore[arg-type]


def submit(locator: Locator | None = None) -> tuple[SubmitReport, Photos, Repo]:
    photos, repo = Photos(), Repo()
    use_case = SubmitReport(
        Catalog(), locator or Locator(), photos, repo, Idem(), Clock(), b"secret"
    )
    return use_case, photos, repo


def test_submit_creates_received_report_with_hashed_token() -> None:
    use_case, photos, repo = submit()
    result = use_case.execute(command(uuid4()))
    assert photos.stored == 1 and len(repo.added) == 1
    assert repo.added[0].reporter_token_hash == token_hash(result.reporter_token)
    assert result.reporter_token not in repr(repo.added[0])  # nunca en claro


def test_retry_with_same_key_returns_same_code_and_token_without_duplicates() -> None:
    use_case, photos, repo = submit()
    key = uuid4()
    first = use_case.execute(command(key))
    again = use_case.execute(command(key))
    assert (again.public_code, again.reporter_token, again.replayed) == (
        first.public_code,
        first.reporter_token,
        True,
    )
    assert photos.stored == 1 and len(repo.added) == 1
    with pytest.raises(IdempotencyConflict):
        use_case.execute(command(key, lat=6.31))


def test_out_of_coverage_is_rejected_before_storing_the_photo() -> None:
    use_case, photos, repo = submit(Locator(enabled=False))
    with pytest.raises(OutOfCoverage, match="Tejelo"):
        use_case.execute(command(uuid4()))
    assert photos.stored == 0 and not repo.added  # no se guarda nada de quien no se atiende


def test_unknown_category_is_rejected() -> None:
    use_case, _, _ = submit()
    with pytest.raises(CategoryInactive):
        use_case.execute(command(uuid4(), category_code="NO_EXISTE"))


def add_photo(repo: Repo) -> AddReporterPhoto:
    return AddReporterPhoto(repo, Photos(), Clock())  # type: ignore[arg-type]


def test_reporter_photo_rules() -> None:
    repo = Repo()
    repo.view = ReporterView(uuid4(), ReportStatus.NEEDS_INFO, token_hash("tok"), 1)
    with pytest.raises(InvalidReporterToken):
        add_photo(repo).execute("EV-7K3M9Q2A", "otro", b"x")
    add_photo(repo).execute("EV-7K3M9Q2A", "tok", b"x")
    assert repo.reopened is True  # NEEDS_INFO vuelve a revisión al recibir la foto

    repo.view = ReporterView(uuid4(), ReportStatus.REJECTED, token_hash("tok"), 1)
    with pytest.raises(ReportClosed):
        add_photo(repo).execute("EV-7K3M9Q2A", "tok", b"x")
    repo.view = ReporterView(uuid4(), ReportStatus.RECEIVED, token_hash("tok"), MAX_PHOTOS)
    with pytest.raises(InvalidReport):
        add_photo(repo).execute("EV-7K3M9Q2A", "tok", b"x")
