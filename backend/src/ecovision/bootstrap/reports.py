"""Cableado del módulo reports. Aquí, y solo aquí, se conecta con geospatial y media."""

from dataclasses import dataclass, replace
from uuid import UUID

from sqlalchemy import Connection, Engine
from sqlalchemy.exc import IntegrityError

from ecovision.bootstrap.detection import citizen_photo_stored
from ecovision.bootstrap.media import public_urls
from ecovision.modules.geospatial.application.use_cases import LocatePoint
from ecovision.modules.geospatial.domain.model import (
    GeoPoint,
    PointOutsideTerritories,
    snap_to_grid,
)
from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.modules.monitoring.domain.model import PUBLIC_STATUS
from ecovision.modules.monitoring.infrastructure.postgres import PostgresCriticalPointRepository
from ecovision.modules.reports.application.ports import (
    Category,
    CommunitySummary,
    LocatedPlace,
    PublicReportRecord,
)
from ecovision.modules.reports.application.use_cases import (
    AddReporterPhoto,
    GetPublicReport,
    SubmitReport,
    SubmitReportCommand,
    SubmitReportResult,
)
from ecovision.modules.reports.domain.model import (
    LocationSource,
    OutOfCoverage,
    PublicStatus,
    SpecialSubtype,
)
from ecovision.modules.reports.infrastructure.postgres import (
    PostgresReportRepository,
    SqlCategoryCatalog,
    SqlIdempotencyStore,
)
from ecovision.modules.validation.infrastructure.postgres import PostgresValidationRepository
from ecovision.shared.anti_abuse import (
    REPORT_PER_DEVICE,
    REPORT_PER_IP,
    REPORT_PHOTO_PER_IP,
    RateRule,
    enforce,
)
from ecovision.shared.infrastructure.media_repository_sql import SqlMediaRepository
from ecovision.shared.infrastructure.outbox_sql import SqlOutboxWriter
from ecovision.shared.infrastructure.pillow_sanitizer import PillowSanitizer
from ecovision.shared.infrastructure.pseudonymize import pseudonymize
from ecovision.shared.infrastructure.rate_counter_sql import SqlRateCounter
from ecovision.shared.infrastructure.s3_storage import S3Storage
from ecovision.shared.kernel import Clock, SystemClock
from ecovision.shared.media import StoreUploadedImage


@dataclass
class GeoLocator:
    conn: Connection
    gap_tolerance_m: float
    public_cell_m: float

    def locate(self, lat: float, lon: float) -> LocatedPlace:
        try:
            path = LocatePoint(PostgisTerritoryRepository(self.conn), self.gap_tolerance_m).execute(
                lat, lon
            )
        except PointOutsideTerritories as exc:
            raise OutOfCoverage("Por ahora no recibimos reportes en esta ubicación") from exc
        public = snap_to_grid(GeoPoint(lat, lon), self.public_cell_m)
        return LocatedPlace(
            territory_id=path.neighborhood.id,
            neighborhood=path.neighborhood.name,
            commune=path.commune.name,
            reporting_enabled=path.reporting_enabled,
            public_lat=public.lat,
            public_lon=public.lon,
        )


@dataclass
class PrivatePhotoStore:
    conn: Connection
    storage: S3Storage
    bucket: str
    clock: Clock
    analyze: bool = False  # fotos de ciudadanos: las analiza el ai-engine en modo sombra

    def store(self, raw: bytes) -> UUID:
        media_id = StoreUploadedImage(
            PillowSanitizer(), self.storage, SqlMediaRepository(self.conn), self.clock, self.bucket
        ).execute(raw)
        if self.analyze:  # en la misma transacción: sin foto guardada no hay evento
            SqlOutboxWriter(self.conn).add(citizen_photo_stored(media_id, self.clock.now()))
        return media_id


@dataclass
class SqlReportsGateway:
    engine: Engine
    storage: S3Storage
    salt: bytes
    bucket: str
    gap_tolerance_m: float
    public_cell_m: float
    public_bucket: str = "media-public"
    clock: Clock = SystemClock()

    def _limit(self, rule: RateRule, subject: bytes | None) -> None:
        if subject is None:  # sin sujeto conocido no se comparte un contador (ver ARCHITECTURE)
            return
        with self.engine.begin() as conn:  # el intento cuenta aunque el envío falle
            enforce(SqlRateCounter(conn), rule, subject.hex(), self.clock.now())

    def categories(self) -> list[Category]:
        with self.engine.connect() as conn:
            return SqlCategoryCatalog(conn).active()

    def submit(
        self,
        *,
        idempotency_key: UUID,
        category_code: str,
        lat: float,
        lon: float,
        location_source: LocationSource,
        location_accuracy_m: float | None,
        description: str | None,
        special_subtype: SpecialSubtype | None,
        ai_training_consent: bool,
        photo: bytes,
        device_id: str | None,
        ip: str | None,
    ) -> tuple[SubmitReportResult, PublicReportRecord]:
        ip_hash, device_hash = pseudonymize(ip, self.salt), pseudonymize(device_id, self.salt)
        self._limit(REPORT_PER_IP, ip_hash)
        self._limit(REPORT_PER_DEVICE, device_hash)
        cmd = SubmitReportCommand(
            idempotency_key=idempotency_key,
            category_code=category_code,
            lat=lat,
            lon=lon,
            location_source=location_source,
            location_accuracy_m=location_accuracy_m,
            description=description,
            special_subtype=special_subtype,
            ai_training_consent=ai_training_consent,
            photo=photo,
            device_hash=device_hash,
            ip_hash=ip_hash,
        )
        try:
            return self._submit(cmd)
        except IntegrityError:
            # Dos envíos simultáneos con la misma clave: el segundo pierde la carrera y, al
            # repetirse, devuelve el reporte del primero (idempotencia, RN-05).
            return self._submit(cmd)

    def _submit(self, cmd: SubmitReportCommand) -> tuple[SubmitReportResult, PublicReportRecord]:
        with self.engine.begin() as conn:
            reports = PostgresReportRepository(conn)
            result = SubmitReport(
                SqlCategoryCatalog(conn),
                GeoLocator(conn, self.gap_tolerance_m, self.public_cell_m),
                PrivatePhotoStore(conn, self.storage, self.bucket, self.clock, analyze=True),
                reports,
                SqlIdempotencyStore(conn),
                self.clock,
                self.salt,
            ).execute(cmd)
            return result, GetPublicReport(reports).execute(result.public_code)

    def public_report(self, code: str, reporter_token: str | None = None) -> PublicReportRecord:
        with self.engine.connect() as conn:
            record = GetPublicReport(PostgresReportRepository(conn)).execute(code, reporter_token)
            if record.report_id is not None:
                votes = PostgresValidationRepository(conn).summary(record.report_id)
                record = replace(
                    record,
                    community=CommunitySummary(
                        votes.still_present, votes.appears_clean, votes.last_at
                    ),
                )
            if record.critical_point_id is None:
                return record
            state = PostgresCriticalPointRepository(conn).public_state(record.critical_point_id)
            # RN-31: un pendiente nunca muestra fotos; uno aceptado, solo las aprobadas.
            photos = public_urls(
                conn,
                self.public_bucket,
                PostgresReportRepository(conn).photo_ids([record.report_id])
                if record.report_id
                else [],
            )
        if state is None:
            return record
        s = PUBLIC_STATUS[state[1]]  # un reporte aceptado muestra el estado de su lugar (§3.4)
        return replace(
            record,
            point_code=state[0],
            point_status=PublicStatus(s.code, s.label, s.color),
            photo_urls=tuple(photos),
        )

    def add_photo(
        self, code: str, reporter_token: str | None, photo: bytes, ip: str | None
    ) -> None:
        self._limit(REPORT_PHOTO_PER_IP, pseudonymize(ip, self.salt))
        with self.engine.begin() as conn:
            AddReporterPhoto(
                PostgresReportRepository(conn),
                PrivatePhotoStore(conn, self.storage, self.bucket, self.clock, analyze=True),
                self.clock,
            ).execute(code, reporter_token, photo)
