"""Proceso worker: misma imagen que la API, otro punto de entrada.

    python -m ecovision.bootstrap.worker

Entrega el outbox y hace mantenimiento periódico. Termina limpio con Ctrl+C o SIGTERM.
"""

import logging
import signal
import threading
import time

from ecovision.bootstrap.retention import purge_pseudonyms
from ecovision.shared.infrastructure.config import get_settings
from ecovision.shared.infrastructure.db import make_engine
from ecovision.shared.infrastructure.observability import configure_logging
from ecovision.shared.infrastructure.outbox_sql import OutboxDispatcher
from ecovision.shared.kernel import SystemClock
from ecovision.shared.outbox import Handler

# Los módulos registran aquí sus handlers a medida que publiquen eventos (desde F3).
HANDLERS: dict[str, Handler] = {}
POLL_INTERVAL_S = 1.0
PURGE_EVERY_S = 3600.0

log = logging.getLogger("ecovision.worker")


def main() -> None:
    configure_logging()
    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())

    engine = make_engine(get_settings().database_url.get_secret_value())
    dispatcher = OutboxDispatcher(engine, HANDLERS, SystemClock())
    log.info("worker iniciado con %d tipos de evento", len(HANDLERS))
    last_purge = float("-inf")  # primera purga al arrancar
    while not stop.is_set():
        try:
            stats = dispatcher.dispatch_batch()
            if stats:
                log.info("outbox %s", dict(stats))
            if time.monotonic() - last_purge >= PURGE_EVERY_S:
                purged = dispatcher.purge() + purge_pseudonyms(engine, SystemClock().now())
                log.info("mantenimiento %s", dict(purged))
                last_purge = time.monotonic()
        except Exception:
            # Un fallo de infraestructura (p. ej., BD caída) no debe matar el worker.
            log.exception("error en el ciclo del worker; se reintenta")
            stop.wait(POLL_INTERVAL_S * 5)
            continue
        if not stats:
            stop.wait(POLL_INTERVAL_S)
    engine.dispose()
    log.info("worker detenido")


if __name__ == "__main__":
    main()
