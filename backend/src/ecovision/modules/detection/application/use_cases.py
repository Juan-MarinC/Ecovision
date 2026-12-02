from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from ecovision.modules.detection.domain.model import AnalysisResult, ImageRejected
from ecovision.shared.kernel import Clock, new_id


class ImageAnalyzer(Protocol):
    """Puerto hacia el ai-engine (ADR-0003). Lanza EngineUnavailable si hay que reintentar."""

    def analyze(self, analysis_id: UUID, image_url: str) -> AnalysisResult: ...


class ImageLocator(Protocol):
    def url_for(self, media_id: UUID) -> str | None:
        """URL prefirmada de vida corta de la foto privada; None si ya no existe."""
        ...


class AnalysisRepository(Protocol):
    def has_analysis(self, media_id: UUID) -> bool: ...

    def add_completed(
        self, analysis_id: UUID, media_id: UUID, result: AnalysisResult, at: datetime
    ) -> None: ...

    def add_failed(
        self, analysis_id: UUID, media_id: UUID, error_code: str, at: datetime
    ) -> None: ...


@dataclass
class AnalyzePhoto:
    """Guarda la sugerencia automática de una foto y nada más (modo sombra)."""

    analyzer: ImageAnalyzer
    images: ImageLocator
    repo: AnalysisRepository
    clock: Clock

    def execute(self, media_id: UUID) -> None:
        if self.repo.has_analysis(media_id):  # el outbox entrega "al menos una vez"
            return
        url = self.images.url_for(media_id)
        if url is None:
            return
        analysis_id = new_id()
        try:
            result = self.analyzer.analyze(analysis_id, url)
        except ImageRejected as exc:
            self.repo.add_failed(analysis_id, media_id, exc.code, self.clock.now())
            return
        self.repo.add_completed(analysis_id, media_id, result, self.clock.now())
