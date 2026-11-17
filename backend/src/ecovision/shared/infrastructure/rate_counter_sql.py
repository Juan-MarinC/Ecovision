from datetime import datetime

from sqlalchemy import Connection, text


class SqlRateCounter:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def increment(self, bucket_key: str, window_start: datetime) -> int:
        # Upsert atómico: sin carreras aunque lleguen solicitudes simultáneas.
        count: int = self._conn.execute(
            text("""INSERT INTO shared.rate_limit_buckets (bucket_key, window_start, count)
                    VALUES (:k, :w, 1)
                    ON CONFLICT (bucket_key, window_start)
                    DO UPDATE SET count = shared.rate_limit_buckets.count + 1
                    RETURNING count"""),
            {"k": bucket_key, "w": window_start},
        ).scalar_one()
        return count

    def purge_before(self, cutoff: datetime) -> int:
        result = self._conn.execute(
            text("DELETE FROM shared.rate_limit_buckets WHERE window_start < :c"), {"c": cutoff}
        )
        return result.rowcount
