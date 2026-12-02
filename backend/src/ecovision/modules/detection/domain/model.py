"""Resultados del motor de IA (DOMAIN_MODEL §2.5). Son solo sugerencias para el personal: nunca
deciden estados ni se muestran al ciudadano (ARCHITECTURE §8, modo sombra)."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ecovision.shared.kernel import DomainError


class InvalidAnalysis(DomainError):
    code = "INVALID_ANALYSIS"


class ImageRejected(DomainError):
    """El motor no pudo leer la foto: no tiene sentido reintentar."""

    code = "UNREADABLE_IMAGE"


class EngineUnavailable(Exception):
    """Motor caído, lento o con otra versión del contrato: el outbox reintenta con espera."""


@dataclass(frozen=True, slots=True)
class Detection:
    label: str
    confidence: float
    bbox: tuple[float, float, float, float]  # x, y, ancho y alto en fracciones de la foto

    def __post_init__(self) -> None:
        if not 0 < len(self.label) <= 100 or not 0 <= self.confidence <= 1:
            raise InvalidAnalysis("Detección con etiqueta o confianza fuera de rango")
        if not all(0 <= v <= 1 for v in self.bbox):
            raise InvalidAnalysis("Detección con un recuadro fuera de la foto")


@dataclass(frozen=True, slots=True)
class AnalysisResult:
    model_name: str
    model_version: str
    dataset_version: str | None
    quality: Mapping[str, Any]
    detections: tuple[Detection, ...]
    summary: Mapping[str, Any] | None
