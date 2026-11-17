from datetime import UTC, datetime, timedelta

import pytest

from ecovision.shared.anti_abuse import RateLimited, RateRule, enforce

RULE = RateRule("t", limit=3, window=timedelta(minutes=15))
NOW = datetime(2026, 11, 17, 12, 7, 30, tzinfo=UTC)


class Counter:
    def __init__(self) -> None:
        self.counts: dict[tuple[str, datetime], int] = {}

    def increment(self, key: str, window_start: datetime) -> int:
        self.counts[key, window_start] = self.counts.get((key, window_start), 0) + 1
        return self.counts[key, window_start]


def test_window_is_aligned_and_retry_after_points_to_its_end() -> None:
    assert RULE.window_start(NOW) == datetime(2026, 11, 17, 12, 0, tzinfo=UTC)
    assert RULE.retry_after(NOW) == 7 * 60 + 30


def test_enforce_blocks_after_limit_per_subject_and_resets_next_window() -> None:
    counter = Counter()
    for _ in range(3):
        enforce(counter, RULE, "ip-a", NOW)
    with pytest.raises(RateLimited) as exc:
        enforce(counter, RULE, "ip-a", NOW)
    assert exc.value.retry_after_s == 450
    enforce(counter, RULE, "ip-b", NOW)  # otro sujeto, su propio contador
    enforce(counter, RULE, "ip-a", NOW + timedelta(minutes=8))  # nueva ventana
