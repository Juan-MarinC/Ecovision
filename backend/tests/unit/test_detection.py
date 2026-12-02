"""detection en modo sombra: guarda la sugerencia, no repite trabajo y deja reintentar al outbox
si el motor no responde (ADR-0003)."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from ecovision.modules.detection.application.use_cases import AnalyzePhoto
from ecovision.modules.detection.domain.model import (
    AnalysisResult,
    Detection,
    EngineUnavailable,
    ImageRejected,
    InvalidAnalysis,
)

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
RESULT = AnalysisResult("modelo", "1", None, {"acceptable": True}, (), None)


class Clock:
    def now(self) -> datetime:
        return NOW


class Repo:
    def __init__(self) -> None:
        self.rows: dict[UUID, tuple[str, object]] = {}

    def has_analysis(self, media_id: UUID) -> bool:
        return media_id in self.rows

    def add_completed(
        self, _id: UUID, media_id: UUID, result: AnalysisResult, at: datetime
    ) -> None:
        self.rows[media_id] = ("COMPLETED", result)

    def add_failed(self, _id: UUID, media_id: UUID, error_code: str, at: datetime) -> None:
        self.rows[media_id] = ("FAILED", error_code)


class Engine:
    def __init__(self, outcome: AnalysisResult | Exception) -> None:
        self.outcome, self.calls = outcome, 0

    def analyze(self, analysis_id: UUID, image_url: str) -> AnalysisResult:
        self.calls += 1
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


class Images:
    def url_for(self, media_id: UUID) -> str | None:
        return None if media_id == GONE else f"http://storage/{media_id}?firma"


GONE = uuid4()


def run(engine: Engine, repo: Repo, media_id: UUID) -> None:
    AnalyzePhoto(engine, Images(), repo, Clock()).execute(media_id)


def test_stores_the_result_once_even_if_the_event_repeats() -> None:
    engine, repo, media = Engine(RESULT), Repo(), uuid4()
    run(engine, repo, media)
    run(engine, repo, media)
    assert repo.rows[media] == ("COMPLETED", RESULT)
    assert engine.calls == 1


def test_unreadable_photo_is_recorded_and_not_retried() -> None:
    engine, repo, media = Engine(ImageRejected("ilegible")), Repo(), uuid4()
    run(engine, repo, media)
    assert repo.rows[media] == ("FAILED", "UNREADABLE_IMAGE")


def test_engine_down_raises_so_the_outbox_retries() -> None:
    engine, repo, media = Engine(EngineUnavailable("caído")), Repo(), uuid4()
    with pytest.raises(EngineUnavailable):
        run(engine, repo, media)
    assert repo.rows == {}


def test_a_deleted_photo_is_skipped() -> None:
    engine, repo = Engine(RESULT), Repo()
    run(engine, repo, GONE)
    assert engine.calls == 0 and repo.rows == {}


@pytest.mark.parametrize(
    ("label", "confidence", "bbox"),
    [("", 0.5, (0, 0, 1, 1)), ("bolsa", 1.5, (0, 0, 1, 1)), ("bolsa", 0.5, (0, 0, 1.2, 1))],
)
def test_detections_out_of_range_are_rejected(
    label: str, confidence: float, bbox: tuple[float, float, float, float]
) -> None:
    with pytest.raises(InvalidAnalysis):
        Detection(label, confidence, bbox)
