import json
from collections import Counter
from collections.abc import Mapping
from datetime import timedelta

from sqlalchemy import Connection, Engine, text

from ecovision.shared.kernel import Clock
from ecovision.shared.outbox import Handler, OutboxEvent, RetryPolicy


class SqlOutboxWriter:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def add(self, event: OutboxEvent) -> None:
        self._conn.execute(
            text("""INSERT INTO shared.outbox (event_id, event_type, schema_version, aggregate_type,
                                               aggregate_id, payload, occurred_at)
                    VALUES (:id, :type, :version, :agg_type, :agg_id, CAST(:payload AS jsonb),
                            :occurred_at)"""),
            {
                "id": event.event_id,
                "type": event.event_type,
                "version": event.schema_version,
                "agg_type": event.aggregate_type,
                "agg_id": event.aggregate_id,
                "payload": json.dumps(dict(event.payload)),
                "occurred_at": event.occurred_at,
            },
        )


_CLAIM = text("""
    SELECT id, event_id, event_type, schema_version, aggregate_type, aggregate_id, payload,
           occurred_at, attempts
    FROM shared.outbox
    WHERE processed_at IS NULL AND available_at <= :now AND attempts < :max
      AND event_type = ANY(:types)
    ORDER BY id
    LIMIT :limit
    FOR UPDATE SKIP LOCKED
""")


DEFAULT_POLICY = RetryPolicy()


class OutboxDispatcher:
    """Entrega eventos pendientes. Varios workers pueden correr a la vez: SKIP LOCKED evita que
    dos procesen el mismo evento. Solo reclama tipos con handler; los demás quedan pendientes y
    visibles en lugar de agotar sus reintentos."""

    def __init__(
        self,
        engine: Engine,
        handlers: Mapping[str, Handler],
        clock: Clock,
        policy: RetryPolicy = DEFAULT_POLICY,
    ) -> None:
        self._engine, self._handlers, self._clock, self._policy = engine, handlers, clock, policy

    def dispatch_batch(self, limit: int = 20) -> Counter[str]:
        result: Counter[str] = Counter()
        if not self._handlers:
            return result
        now = self._clock.now()
        # shortcut: el handler corre dentro de la transacción que bloquea la fila; si aparecen
        # handlers lentos (p. ej., llamadas a la IA), marcar "en curso" y procesar fuera de ella.
        with self._engine.begin() as conn:
            rows = conn.execute(
                _CLAIM,
                {
                    "now": now,
                    "max": self._policy.max_attempts,
                    "types": list(self._handlers),
                    "limit": limit,
                },
            ).all()
            for row in rows:
                event = OutboxEvent(
                    event_type=row.event_type,
                    aggregate_type=row.aggregate_type,
                    aggregate_id=row.aggregate_id,
                    payload=row.payload,
                    occurred_at=row.occurred_at,
                    schema_version=row.schema_version,
                    event_id=row.event_id,
                )
                savepoint = conn.begin_nested()  # un fallo no revierte los demás eventos
                try:
                    self._handlers[row.event_type](event)
                    savepoint.commit()
                except Exception as exc:  # noqa: BLE001 - cualquier fallo del handler se reintenta
                    savepoint.rollback()
                    attempts = row.attempts + 1
                    conn.execute(
                        text("""UPDATE shared.outbox SET attempts = :a, last_error = :err,
                                       available_at = :next WHERE id = :id"""),
                        {
                            "a": attempts,
                            "err": f"{type(exc).__name__}: {exc}"[:1000],
                            "next": now + self._policy.delay_after(attempts),
                            "id": row.id,
                        },
                    )
                    result["failed"] += 1
                    continue
                conn.execute(
                    text(
                        "UPDATE shared.outbox SET processed_at = :now, attempts = attempts + 1"
                        " WHERE id = :id"
                    ),
                    {"now": now, "id": row.id},
                )
                result["processed"] += 1
        return result

    def purge(
        self,
        processed_older_than: timedelta = timedelta(days=30),
        rate_buckets_older_than: timedelta = timedelta(days=1),
    ) -> Counter[str]:
        """[H] Mantenimiento: eventos ya entregados y contadores de frecuencia vencidos."""
        now = self._clock.now()
        with self._engine.begin() as conn:
            outbox = conn.execute(
                text("DELETE FROM shared.outbox WHERE processed_at < :cut"),
                {"cut": now - processed_older_than},
            ).rowcount
            buckets = conn.execute(
                text("DELETE FROM shared.rate_limit_buckets WHERE window_start < :cut"),
                {"cut": now - rate_buckets_older_than},
            ).rowcount
        return Counter(outbox=outbox, rate_buckets=buckets)
