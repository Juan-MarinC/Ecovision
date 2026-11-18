import hashlib
import hmac
from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from ecovision.modules.reports.application.ports import (
    CategoryCatalog,
    CriticalPoints,
    DecisionRecord,
    IdempotencyStore,
    ModerationRepository,
    ModerationView,
    NewReport,
    PhotoStore,
    PublicReportRecord,
    ReportRepository,
    TerritoryLocator,
)
from ecovision.modules.reports.domain.model import (
    MAX_PHOTOS,
    TERMINAL,
    CategoryInactive,
    Decision,
    IdempotencyConflict,
    InvalidReport,
    InvalidReporterToken,
    LocationSource,
    OutOfCoverage,
    PointMode,
    RejectReason,
    ReportClosed,
    ReportNotFound,
    ReportStatus,
    SpecialSubtype,
    decided_status,
    new_public_code,
    normalize_description,
    normalize_public_code,
    resolve_subtype,
    validate_info_message,
)
from ecovision.shared.audit import AuditLog
from ecovision.shared.kernel import Clock, VersionConflict, new_id

IDEMPOTENCY_SCOPE = "submit-report"


def token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


@dataclass(frozen=True, slots=True)
class SubmitReportCommand:
    idempotency_key: UUID
    category_code: str
    lat: float
    lon: float
    location_source: LocationSource
    location_accuracy_m: float | None
    description: str | None
    special_subtype: SpecialSubtype | None
    ai_training_consent: bool
    photo: bytes
    device_hash: bytes | None
    ip_hash: bytes | None


@dataclass(frozen=True, slots=True)
class SubmitReportResult:
    public_code: str
    reporter_token: str
    replayed: bool


@dataclass
class SubmitReport:
    categories: CategoryCatalog
    locator: TerritoryLocator
    photos: PhotoStore
    reports: ReportRepository
    idempotency: IdempotencyStore
    clock: Clock
    token_secret: bytes

    def _reporter_token(self, key: UUID) -> str:
        # Derivado de la clave de idempotencia: un reenvío recupera el MISMO token sin que el
        # servidor lo guarde en claro (solo su hash, RN-03).
        return hmac.new(self.token_secret, f"reporter:{key}".encode(), hashlib.sha256).hexdigest()

    def execute(self, cmd: SubmitReportCommand) -> SubmitReportResult:
        request_hash = hashlib.sha256(
            repr(
                (
                    cmd.category_code,
                    cmd.lat,
                    cmd.lon,
                    cmd.location_source,
                    cmd.description,
                    cmd.special_subtype,
                    hashlib.sha256(cmd.photo).hexdigest(),
                )
            ).encode()
        ).digest()
        token = self._reporter_token(cmd.idempotency_key)
        previous = self.idempotency.get(IDEMPOTENCY_SCOPE, cmd.idempotency_key)
        if previous is not None:  # RN-05
            if not hmac.compare_digest(previous.request_hash, request_hash):
                raise IdempotencyConflict("Esta clave ya se usó con otros datos")
            return SubmitReportResult(self.reports.code_of(previous.report_id), token, True)

        if cmd.category_code not in {c.code for c in self.categories.active()}:
            raise CategoryInactive("La categoría no existe o no está activa")
        subtype = resolve_subtype(cmd.category_code, cmd.special_subtype)
        description = normalize_description(cmd.description)
        if cmd.location_accuracy_m is not None and not 0 <= cmd.location_accuracy_m <= 10_000:
            raise InvalidReport("La precisión de la ubicación no es válida")

        place = self.locator.locate(cmd.lat, cmd.lon)  # RN-04: el territorio lo decide el servidor
        if not place.reporting_enabled:  # RN-01
            raise OutOfCoverage(
                f"Por ahora no recibimos reportes en {place.neighborhood}."
                " Pronto ampliaremos la zona."
            )

        media_id = self.photos.store(cmd.photo)  # sanea y guarda privada (RN-25)
        now = self.clock.now()
        code = next(c for c in iter(new_public_code, None) if not self.reports.code_exists(c))
        report_id = new_id()
        self.reports.add(
            NewReport(
                id=report_id,
                public_code=code,
                category_code=cmd.category_code,
                special_subtype=subtype,
                description=description,
                lat=cmd.lat,
                lon=cmd.lon,
                location_source=cmd.location_source,
                location_accuracy_m=cmd.location_accuracy_m,
                place=place,
                reporter_token_hash=token_hash(token),
                device_hash=cmd.device_hash,
                ip_hash=cmd.ip_hash,
                ai_training_consent=cmd.ai_training_consent,
                photo_media_id=media_id,
                submitted_at=now,
            )
        )
        self.idempotency.save(IDEMPOTENCY_SCOPE, cmd.idempotency_key, request_hash, report_id, now)
        return SubmitReportResult(code, token, False)


@dataclass
class GetPublicReport:
    reports: ReportRepository

    def execute(self, raw_code: str, reporter_token: str | None = None) -> PublicReportRecord:
        code = normalize_public_code(raw_code)
        record = self.reports.public_view(code)
        if record is None:
            raise ReportNotFound("No encontramos un reporte con ese código")
        if record.info_request is None:
            return record
        # El código sale en el mapa: el mensaje del moderador solo lo ve quien reportó (token).
        view = self.reports.reporter_view(code)
        owner = (
            reporter_token is not None
            and view is not None
            and hmac.compare_digest(token_hash(reporter_token), view.reporter_token_hash)
        )
        return record if owner else replace(record, info_request=None)


@dataclass
class AddReporterPhoto:
    """RN-08: solo con el reporter_token, mientras el reporte siga abierto."""

    reports: ReportRepository
    photos: PhotoStore
    clock: Clock

    def execute(self, raw_code: str, reporter_token: str | None, photo: bytes) -> datetime:
        view = self.reports.reporter_view(normalize_public_code(raw_code))
        if view is None:
            raise ReportNotFound("No encontramos un reporte con ese código")
        if not reporter_token or not hmac.compare_digest(
            token_hash(reporter_token), view.reporter_token_hash
        ):
            raise InvalidReporterToken("No pudimos confirmar que este reporte es tuyo")
        if view.status in TERMINAL:
            raise ReportClosed("Este reporte ya fue revisado y no admite más fotos")
        if view.photo_count >= MAX_PHOTOS:
            raise InvalidReport(f"Un reporte admite como máximo {MAX_PHOTOS} fotos")
        media_id = self.photos.store(photo)
        now = self.clock.now()
        self.reports.add_reporter_photo(
            view.id, media_id, reopen=view.status is ReportStatus.NEEDS_INFO, now=now
        )
        return now


# --- Moderación (RN-06, RN-07, RN-10, RN-11) --------------------------------------------------


@dataclass(frozen=True, slots=True)
class DecisionCommand:
    report_id: UUID
    expected_version: int
    decision: Decision
    actor_id: UUID
    point_mode: PointMode | None = None
    point_id: UUID | None = None
    duplicate_of: UUID | None = None
    reason: RejectReason | None = None
    message: str | None = None


@dataclass
class DecideReport:
    """La autorización territorial la aplica el composition root antes de llamar aquí."""

    reports: ModerationRepository
    points: CriticalPoints
    audit: AuditLog
    clock: Clock

    def execute(self, cmd: DecisionCommand) -> tuple[ReportStatus, int]:
        view = self.reports.moderation_view(cmd.report_id)
        if view is None:
            raise ReportNotFound("No existe ese reporte")
        if view.version != cmd.expected_version:
            raise VersionConflict("Otro moderador cambió este reporte. Recarga y vuelve a intentar")
        to_status = decided_status(view.status, cmd.decision)

        point_id = duplicate_of = message = reason = None
        match cmd.decision:
            case Decision.ACCEPT:
                point_id = self._point_for(view, cmd)
            case Decision.REJECT:
                if cmd.reason is None:
                    raise InvalidReport("Indica el motivo del rechazo")
                reason = cmd.reason.value
            case Decision.MARK_DUPLICATE:
                duplicate_of = self._duplicate_target(view, cmd.duplicate_of)
            case Decision.REQUEST_INFO:
                message = validate_info_message(cmd.message)

        version = self.reports.apply_decision(
            DecisionRecord(
                report_id=view.id,
                expected_version=view.version,
                from_status=view.status,
                to_status=to_status,
                critical_point_id=point_id,
                duplicate_of=duplicate_of,
                info_message=message,
                reason_code=reason,
                actor_id=cmd.actor_id,
                now=self.clock.now(),
            )
        )
        self.audit.record(
            action=f"REPORT_{cmd.decision.value}",
            actor_type="STAFF",
            actor_id=cmd.actor_id,
            resource_type="report",
            resource_id=view.id,
            after={
                "from": view.status.value,
                "to": to_status.value,
                "critical_point_id": str(point_id) if point_id else None,
                "duplicate_of": str(duplicate_of) if duplicate_of else None,
                "reason": reason,
            },
        )
        return to_status, version

    def _point_for(self, view: ModerationView, cmd: DecisionCommand) -> UUID:
        mode = cmd.point_mode or PointMode.NEW
        if mode is PointMode.NEW:
            return self.points.open(view, cmd.actor_id)
        if cmd.point_id is None:
            raise InvalidReport("Indica el punto crítico")
        if mode is PointMode.LINK:
            self.points.link(cmd.point_id)
        else:
            self.points.reopen(cmd.point_id, cmd.actor_id)
        return cmd.point_id

    def _duplicate_target(self, view: ModerationView, target: UUID | None) -> UUID:
        if target is None or target == view.id:
            raise InvalidReport("Indica el reporte original (distinto de este)")
        root = self.reports.duplicate_root(target)
        if root is None or root[0] == view.id:
            raise InvalidReport("El reporte original no existe")
        if root[1] is ReportStatus.REJECTED:
            raise InvalidReport("No se puede unir a un reporte rechazado")
        return root[0]
