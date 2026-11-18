"""Indicadores básicos con definición explícita (UX §5 Pantalla 1, ARCHITECTURE §3). Python puro.

RN-31: los reportes pendientes nunca se cuentan como puntos críticos."""

from dataclasses import dataclass
from datetime import datetime, timedelta

RECENT = timedelta(days=30)  # [H] ventana de "recibidos" y "recuperados"
LAST_WEEK = timedelta(days=7)


@dataclass(frozen=True, slots=True)
class Indicator:
    code: str
    label: str
    definition: str


REPORTS_RECEIVED = Indicator(
    "REPORTS_RECEIVED",
    "Reportes recibidos",
    "Reportes enviados por la ciudadanía en los últimos 30 días, en cualquier estado.",
)
REPORTS_LAST_WEEK = Indicator(
    "REPORTS_LAST_7_DAYS",
    "Reportes de la última semana",
    "Reportes enviados por la ciudadanía en los últimos 7 días, en cualquier estado.",
)
ACTIVE_POINTS = Indicator(
    "ACTIVE_CRITICAL_POINTS",
    "Puntos críticos activos",
    "Lugares confirmados por moderación cuya limpieza aún no está verificada (problema "
    "confirmado, en limpieza o limpieza por verificar). No incluye reportes pendientes.",
)
PENDING_REPORTS = Indicator(
    "PENDING_VERIFICATION",
    "Reportes pendientes de verificación",
    "Reportes que la moderación aún no decide (recibidos, en revisión o esperando "
    "información). No son puntos críticos.",
)
INTERVENTIONS_IN_PROGRESS = Indicator(
    "INTERVENTIONS_IN_PROGRESS",
    "Intervenciones en curso",
    "Limpiezas iniciadas que aún no se han terminado ni cancelado.",
)
RECOVERED_PLACES = Indicator(
    "RECOVERED_PLACES",
    "Lugares recuperados",
    "Lugares con la limpieza verificada por moderación en los últimos 30 días.",
)

DASHBOARD = (
    REPORTS_RECEIVED,
    ACTIVE_POINTS,
    PENDING_REPORTS,
    INTERVENTIONS_IN_PROGRESS,
    RECOVERED_PLACES,
)
# Portada ciudadana (API_DESIGN §2.5): cifras sencillas, sin gráficos.
PUBLIC_SUMMARY = (ACTIVE_POINTS, RECOVERED_PLACES, REPORTS_LAST_WEEK)


@dataclass(frozen=True, slots=True)
class RecentReport:
    public_code: str
    category_code: str
    status: str
    submitted_at: datetime
