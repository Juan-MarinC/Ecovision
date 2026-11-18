"""Lecturas públicas del mapa, la lista y la ficha de un lugar (API_DESIGN §2.3).

Componen reports (pendientes), monitoring (lugares) e interventions; por eso viven en el
composition root. Mapa y lista usan la MISMA consulta: para un mismo filtro muestran los mismos
elementos (criterio de F4). Solo salen ubicaciones aproximadas y estados proyectados (RN-31)."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel
from sqlalchemy import Engine

from ecovision.bootstrap.media import public_urls
from ecovision.modules.geospatial.infrastructure.postgis_repository import (
    PostgisTerritoryRepository,
)
from ecovision.modules.interventions.infrastructure.postgres import (
    PostgresInterventionRepository,
)
from ecovision.modules.monitoring.application.use_cases import CriticalPointNotFound
from ecovision.modules.monitoring.domain.model import PUBLIC_STATUS
from ecovision.modules.monitoring.infrastructure.postgres import PostgresCriticalPointRepository
from ecovision.modules.reports.domain.model import ReportStatus, public_status
from ecovision.modules.reports.infrastructure.postgres import PostgresReportRepository
from ecovision.modules.validation.infrastructure.postgres import PostgresValidationRepository
from ecovision.shared.kernel import Clock, DomainError, SystemClock
from ecovision.shared.kernel.params import InvalidCursor

MAP_LIMIT = 2000  # [H] API_DESIGN §2.3: más allá, el cliente debe acercar el mapa
RESOLVED_VISIBLE = timedelta(days=90)  # [H] los lugares limpios se muestran 90 días
NEEDS_CHECK_AFTER = timedelta(hours=72)  # [H] sin aportes en 72 h, un lugar pide confirmación
PUBLIC_CACHE = "public, max-age=30"
PENDING = public_status(ReportStatus.RECEIVED)
_POINT_BY_CODE = {s.code: status for status, s in PUBLIC_STATUS.items()}


class PublicCode(StrEnum):
    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    CONFIRMED = "CONFIRMED"
    IN_CLEANUP = "IN_CLEANUP"
    CLEANUP_TO_VERIFY = "CLEANUP_TO_VERIFY"
    RESOLVED = "RESOLVED"


class InvalidMapQuery(DomainError):
    code = "INVALID_MAP_QUERY"


@dataclass(frozen=True, slots=True)
class MapItem:
    kind: str  # "report" | "critical_point"
    code: str
    status_code: str
    status_label: str
    status_color: str
    category_code: str | None
    category_name: str | None
    recurrence: int
    lat: float
    lon: float
    neighborhood: str
    updated_at: datetime
    distance_m: float | None


@dataclass
class PublicMap:
    engine: Engine
    public_bucket: str = "media-public"
    clock: Clock = SystemClock()

    def items(
        self,
        *,
        statuses: list[PublicCode] | None,
        category: str | None,
        bbox: tuple[float, float, float, float] | None = None,
        territory_id: UUID | None = None,
        near: tuple[float, float] | None = None,
        before: tuple[datetime, str] | None = None,
        limit: int,
    ) -> list[MapItem]:
        wanted = set(statuses or PublicCode)
        point_statuses = [_POINT_BY_CODE[c.value] for c in wanted if c.value in _POINT_BY_CODE]
        before = None if near else before  # shortcut: por distancia no hay cursor, solo top N
        with self.engine.connect() as conn:
            reports = PostgresReportRepository(conn)
            territories = (
                PostgisTerritoryRepository(conn).descendant_ids([territory_id])
                if territory_id
                else None
            )
            common: dict[str, Any] = {
                "bbox": bbox,
                "territory_ids": territories,
                "near": near,
                "before": before,
                "limit": limit,
            }
            pending = (
                reports.public_pending(category=category, **common)
                if PublicCode.PENDING_VERIFICATION in wanted
                else []
            )
            points = (
                PostgresCriticalPointRepository(conn).public_points(
                    statuses=point_statuses,
                    resolved_since=self.clock.now() - RESOLVED_VISIBLE,
                    point_ids=reports.points_in_category(category) if category else None,
                    **common,
                )
                if point_statuses
                else []
            )
            categories: dict[UUID, tuple[str | None, str | None]] = dict(
                reports.point_categories([p.id for p in points])
            )
        merged = [
            MapItem(
                "report",
                r.public_code,
                PENDING.code,
                PENDING.label,
                PENDING.color,
                r.category_code,
                r.category_name,
                0,
                r.lat,
                r.lon,
                r.neighborhood,
                r.updated_at,
                r.distance_m,
            )
            for r in pending
        ] + [
            MapItem(
                "critical_point",
                p.public_code,
                PUBLIC_STATUS[p.status].code,
                PUBLIC_STATUS[p.status].label,
                PUBLIC_STATUS[p.status].color,
                categories.get(p.id, (None, None))[0],
                categories.get(p.id, (None, None))[1],
                p.recurrence_count,
                p.lat,
                p.lon,
                p.neighborhood,
                p.updated_at,
                p.distance_m,
            )
            for p in points
        ]
        # Cada fuente ya viene ordenada y limitada: el top N de la mezcla es el top N real.
        if near:
            merged.sort(key=lambda i: (i.distance_m or 0.0, i.code))
        else:
            merged.sort(key=lambda i: (i.updated_at, i.code), reverse=True)
        return merged[:limit]


# --- HTTP -----------------------------------------------------------------------------------------


class StatusOut(BaseModel):
    code: str
    label: str
    color: str


class CategoryOut(BaseModel):
    code: str
    name: str


class ItemOut(BaseModel):
    kind: str
    code: str
    status: StatusOut
    category: CategoryOut | None
    recurrence: int
    lat: float
    lon: float
    neighborhood: str
    updated_at: datetime
    distance_m: float | None


class ItemsOut(BaseModel):
    items: list[ItemOut]
    next_cursor: str | None


class TerritoryOut(BaseModel):
    neighborhood: str
    commune: str


class PointOut(BaseModel):
    lat: float
    lon: float


class HistoryOut(BaseModel):
    at: datetime
    label: str


class InterventionOut(BaseModel):
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    organization: str | None
    photos_before: list[str]
    photos_after: list[str]


class CommunityOut(BaseModel):
    still_present: int
    appears_clean: int
    last_at: datetime | None


class PlaceOut(BaseModel):
    code: str
    status: StatusOut
    category: CategoryOut | None
    territory: TerritoryOut
    public_location: PointOut
    first_reported_at: datetime
    reports_count: int
    recurrence_count: int
    photos: list[str]
    validation_summary: CommunityOut
    interventions: list[InterventionOut]
    history: list[HistoryOut]


# Etiquetas del historial público: sin "punto crítico" ni "reincidencia" (§3.4, Q-1).
_HISTORY_REASON = {
    "RECURRENCE": "El problema volvió a aparecer",
    "CLEANUP_REJECTED": "La limpieza aún no es suficiente",
}
_INTERVENTION_LABEL = {
    "PLANNED": "Programada",
    "IN_PROGRESS": "En curso",
    "COMPLETED": "Terminada",
}


def _bbox(raw: str) -> tuple[float, float, float, float]:
    try:
        min_lon, min_lat, max_lon, max_lat = (float(v) for v in raw.split(","))
    except ValueError:
        raise InvalidMapQuery("bbox debe ser minLon,minLat,maxLon,maxLat") from None
    if not (-180 <= min_lon < max_lon <= 180 and -90 <= min_lat < max_lat <= 90):
        raise InvalidMapQuery("bbox fuera de rango")
    return min_lon, min_lat, max_lon, max_lat


def _near(raw: str | None) -> tuple[float, float] | None:
    if raw is None:
        return None
    try:
        lat, lon = (float(v) for v in raw.split(","))
    except ValueError:
        raise InvalidMapQuery("near debe ser lat,lon") from None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise InvalidMapQuery("near fuera de rango")
    return lat, lon


def _cursor(raw: str | None) -> tuple[datetime, str] | None:
    if raw is None:
        return None
    at, _, code = raw.rpartition("_")
    try:
        return datetime.fromisoformat(at), code
    except ValueError:
        raise InvalidCursor("El cursor de paginación no es válido") from None


def _item(i: MapItem) -> ItemOut:
    return ItemOut(
        kind=i.kind,
        code=i.code,
        status=StatusOut(code=i.status_code, label=i.status_label, color=i.status_color),
        category=CategoryOut(code=i.category_code, name=i.category_name)
        if i.category_code and i.category_name
        else None,
        recurrence=i.recurrence,
        lat=i.lat,
        lon=i.lon,
        neighborhood=i.neighborhood,
        updated_at=i.updated_at,
        distance_m=None if i.distance_m is None else round(i.distance_m),
    )


def build_router(public_map: PublicMap) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["map"])
    Statuses = Annotated[list[PublicCode] | None, Query(alias="status")]
    Category = Annotated[str | None, Query(max_length=40)]

    @router.get("/map/features")
    def features(
        response: Response,
        bbox: Annotated[str, Query(max_length=100)],
        status: Statuses = None,
        category: Category = None,
    ) -> dict[str, object]:
        """GeoJSON del mapa. `truncated` pide al cliente acercarse."""
        items = public_map.items(
            statuses=status, category=category, bbox=_bbox(bbox), limit=MAP_LIMIT + 1
        )
        response.headers["Cache-Control"] = PUBLIC_CACHE
        return {
            "type": "FeatureCollection",
            "truncated": len(items) > MAP_LIMIT,
            "features": [
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [i.lon, i.lat]},
                    "properties": _item(i).model_dump(
                        mode="json", exclude={"lat", "lon", "distance_m"}
                    ),
                }
                for i in items[:MAP_LIMIT]
            ],
        }

    @router.get("/map/items", response_model=ItemsOut)
    def items(
        response: Response,
        territory_id: UUID | None = None,
        status: Statuses = None,
        category: Category = None,
        near: Annotated[str | None, Query(max_length=60)] = None,
        cursor: Annotated[str | None, Query(max_length=100)] = None,
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
    ) -> ItemsOut:
        """La alternativa en lista del mapa (UX §4, Pantalla 3): mismos elementos y estados."""
        point = _near(near)
        found = public_map.items(
            statuses=status,
            category=category,
            territory_id=territory_id,
            near=point,
            before=_cursor(cursor),
            limit=limit,
        )
        last = found[-1] if len(found) == limit and point is None else None
        response.headers["Cache-Control"] = PUBLIC_CACHE
        return ItemsOut(
            items=[_item(i) for i in found],
            next_cursor=f"{last.updated_at.isoformat()}_{last.code}" if last else None,
        )

    @router.get("/community/needs-verification", response_model=ItemsOut)
    def needs_verification(
        response: Response,
        territory_id: UUID | None = None,
        near: Annotated[str | None, Query(max_length=60)] = None,
        limit: Annotated[int, Query(ge=1, le=50)] = 20,
    ) -> ItemsOut:
        """ "Ayudar a mi comunidad": primero las limpiezas por verificar, luego lo que lleva
        tiempo sin confirmaciones. Sin `near`, lo más antiguo primero. Sin datos de autores."""
        point = _near(near)
        # shortcut: revisa los 200 más relevantes; con más volumen, filtrar en SQL.
        candidates = public_map.items(
            statuses=[c for c in PublicCode if c is not PublicCode.RESOLVED],
            category=None,
            territory_id=territory_id,
            near=point,
            limit=200,
        )
        with public_map.engine.connect() as conn:
            recent = PostgresValidationRepository(conn).validated_codes_since(
                public_map.clock.now() - NEEDS_CHECK_AFTER
            )
        to_verify = PublicCode.CLEANUP_TO_VERIFY.value
        chosen = [i for i in candidates if i.status_code == to_verify or i.code not in recent]
        if point is None:
            chosen.sort(key=lambda i: i.updated_at)
        chosen.sort(key=lambda i: i.status_code != to_verify)  # estable: conserva el orden
        response.headers["Cache-Control"] = PUBLIC_CACHE
        return ItemsOut(items=[_item(i) for i in chosen[:limit]], next_cursor=None)

    @router.get("/critical-points/{code}", response_model=PlaceOut)
    def place(code: str, response: Response) -> PlaceOut:
        """Ficha pública de un lugar: estado, historial y limpiezas (sin datos de personas)."""
        with public_map.engine.connect() as conn:
            point = PostgresCriticalPointRepository(conn).public_detail(code.strip().upper())
            if point is None:
                raise CriticalPointNotFound("No encontramos ese lugar")
            reports = PostgresReportRepository(conn)
            linked = reports.linked_to_point(point.id)
            category = reports.point_categories([point.id]).get(point.id)
            interventions = PostgresInterventionRepository(conn).public_for_point(point.id)
            community = PostgresValidationRepository(conn).summary(point.id)
            bucket = public_map.public_bucket
            # Solo las aprobadas por moderación (ADR-0011); public_urls descarta el resto.
            report_photos = public_urls(conn, bucket, reports.photo_ids([r[0] for r in linked]))
            phase_photos = [
                {
                    phase: public_urls(conn, bucket, [m for m, ph in i.photos if ph.value == phase])
                    for phase in ("BEFORE", "AFTER")
                }
                for i in interventions
            ]
        status = PUBLIC_STATUS[point.status]
        response.headers["Cache-Control"] = PUBLIC_CACHE
        return PlaceOut(
            code=point.public_code,
            status=StatusOut(code=status.code, label=status.label, color=status.color),
            category=CategoryOut(code=category[0], name=category[1]) if category else None,
            territory=TerritoryOut(neighborhood=point.neighborhood, commune=point.commune),
            public_location=PointOut(lat=point.lat, lon=point.lon),
            first_reported_at=point.opened_at,
            reports_count=len(linked),
            recurrence_count=point.recurrence_count,
            photos=report_photos,
            validation_summary=CommunityOut(
                still_present=community.still_present,
                appears_clean=community.appears_clean,
                last_at=community.last_at,
            ),
            interventions=[
                InterventionOut(
                    status=_INTERVENTION_LABEL[i.status.value],
                    started_at=i.started_at,
                    completed_at=i.completed_at,
                    organization=i.organization,
                    photos_before=photos["BEFORE"],
                    photos_after=photos["AFTER"],
                )
                for i, photos in zip(interventions, phase_photos, strict=True)
            ],
            history=[
                HistoryOut(
                    at=at,
                    label=_HISTORY_REASON.get(reason or "", PUBLIC_STATUS[to_status].label),
                )
                for to_status, reason, at in point.history
            ],
        )

    return router
