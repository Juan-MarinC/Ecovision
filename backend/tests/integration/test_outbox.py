"""Outbox real contra PostgreSQL. Cada test usa tipos de evento únicos para no tocar otros datos."""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Lock
from uuid import uuid4

import pytest
from sqlalchemy import Engine, text

from ecovision.shared.infrastructure.outbox_sql import OutboxDispatcher, SqlOutboxWriter
from ecovision.shared.outbox import OutboxEvent, RetryPolicy

pytestmark = pytest.mark.integration


class Clock:
    def __init__(self) -> None:
        self.t = datetime.now(UTC)

    def now(self) -> datetime:
        return self.t


@pytest.fixture
def event_type(app_engine: Engine) -> Iterator[str]:
    name = f"Test{uuid4().hex}"
    yield name
    with app_engine.begin() as conn:
        conn.execute(text("DELETE FROM shared.outbox WHERE event_type = :t"), {"t": name})


def publish(engine: Engine, event_type: str, n: int = 1) -> list[OutboxEvent]:
    events = [
        OutboxEvent(event_type, "Test", uuid4(), {"i": i}, datetime.now(UTC)) for i in range(n)
    ]
    with engine.begin() as conn:
        for e in events:
            SqlOutboxWriter(conn).add(e)
    return events


def test_event_is_not_visible_if_the_business_transaction_rolls_back(
    app_engine: Engine, event_type: str
) -> None:
    with app_engine.connect() as conn:
        SqlOutboxWriter(conn).add(OutboxEvent(event_type, "Test", uuid4(), {}, datetime.now(UTC)))
        conn.rollback()
    seen: list[OutboxEvent] = []
    assert not OutboxDispatcher(app_engine, {event_type: seen.append}, Clock()).dispatch_batch()


def test_dispatch_delivers_once_with_payload(app_engine: Engine, event_type: str) -> None:
    [published] = publish(app_engine, event_type)
    seen: list[OutboxEvent] = []
    dispatcher = OutboxDispatcher(app_engine, {event_type: seen.append}, Clock())
    assert dispatcher.dispatch_batch() == {"processed": 1}
    assert dispatcher.dispatch_batch() == {}  # ya entregado
    assert seen[0].event_id == published.event_id and seen[0].payload == {"i": 0}


def test_failures_are_retried_with_backoff_and_isolated(
    app_engine: Engine, event_type: str
) -> None:
    publish(app_engine, event_type, n=2)
    seen: list[int] = []

    def flaky(event: OutboxEvent) -> None:
        if event.payload["i"] == 0:
            raise RuntimeError("servicio externo caído")
        seen.append(event.payload["i"])

    clock = Clock()
    policy = RetryPolicy(max_attempts=2, base_delay=timedelta(seconds=10))
    dispatcher = OutboxDispatcher(app_engine, {event_type: flaky}, clock, policy)
    assert dispatcher.dispatch_batch() == {"processed": 1, "failed": 1}  # el bueno no se revierte
    assert seen == [1]
    assert dispatcher.dispatch_batch() == {}  # en espera: aún no toca reintentar

    clock.t += timedelta(seconds=11)
    assert dispatcher.dispatch_batch() == {"failed": 1}
    clock.t += timedelta(hours=1)
    assert dispatcher.dispatch_batch() == {}  # agotó los reintentos: queda para revisión

    with app_engine.connect() as conn:
        row = conn.execute(
            text("""SELECT attempts, last_error, processed_at FROM shared.outbox
                                   WHERE event_type = :t AND payload->>'i' = '0'"""),
            {"t": event_type},
        ).one()
    assert row.attempts == 2 and row.processed_at is None
    assert "servicio externo caído" in row.last_error


def test_parallel_workers_never_process_the_same_event(app_engine: Engine, event_type: str) -> None:
    publish(app_engine, event_type, n=40)
    seen: list[int] = []
    lock = Lock()

    def handler(event: OutboxEvent) -> None:
        with lock:
            seen.append(event.payload["i"])

    def worker(_: int) -> None:
        dispatcher = OutboxDispatcher(app_engine, {event_type: handler}, Clock())
        while dispatcher.dispatch_batch(limit=5):
            pass

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(worker, range(4)))
    assert sorted(seen) == list(range(40))  # todos, y cada uno exactamente una vez
