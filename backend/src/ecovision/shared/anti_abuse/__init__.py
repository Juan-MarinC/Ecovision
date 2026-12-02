"""Antiabuso: límites de frecuencia (API_DESIGN §5). Sin dependencias de frameworks."""

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

from ecovision.shared.kernel import DomainError


class RateLimited(DomainError):
    code = "RATE_LIMITED"

    def __init__(self, retry_after_s: int) -> None:
        super().__init__("Hiciste demasiadas solicitudes seguidas. Espera un momento.")
        self.retry_after_s = retry_after_s


@dataclass(frozen=True, slots=True)
class RateRule:
    """[H] `limit` solicitudes por `window` para un ámbito (p. ej., login por IP)."""

    scope: str
    limit: int
    window: timedelta

    def window_start(self, now: datetime) -> datetime:
        seconds = self.window.total_seconds()
        return datetime.fromtimestamp(now.timestamp() // seconds * seconds, tz=now.tzinfo)

    def retry_after(self, now: datetime) -> int:
        return max(1, math.ceil((self.window_start(now) + self.window - now).total_seconds()))


class RateCounter(Protocol):
    def increment(self, bucket_key: str, window_start: datetime) -> int:
        """Suma 1 de forma atómica y devuelve el total de la ventana."""
        ...


def enforce(counter: RateCounter, rule: RateRule, subject: str, now: datetime) -> None:
    """`subject` debe estar ya seudonimizado (hash de IP o dispositivo), nunca en claro."""
    if counter.increment(f"{rule.scope}:{subject}", rule.window_start(now)) > rule.limit:
        raise RateLimited(rule.retry_after(now))


LOGIN_PER_IP = RateRule("login-ip", limit=10, window=timedelta(minutes=15))
LOCATE_PER_IP = RateRule("locate-ip", limit=60, window=timedelta(minutes=1))
REPORT_PER_IP = RateRule("report-ip", limit=10, window=timedelta(hours=1))
REPORT_PER_DEVICE = RateRule("report-device", limit=5, window=timedelta(hours=1))
REPORT_PHOTO_PER_IP = RateRule("report-photo-ip", limit=20, window=timedelta(hours=1))
VALIDATION_PER_IP = RateRule("validation-ip", limit=30, window=timedelta(hours=1))
# Mapa, lista, fichas y consulta por código. Varios vecinos pueden compartir IP (CGNAT móvil):
# revisar con el tráfico del piloto.
PUBLIC_READ_PER_IP = RateRule("public-read-ip", limit=120, window=timedelta(minutes=1))
