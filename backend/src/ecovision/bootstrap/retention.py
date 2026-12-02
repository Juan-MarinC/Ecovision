"""Retención de seudónimos (PRIVACY_COMPLIANCE §3). La corre el worker con el resto del
mantenimiento.

Pasado el plazo se borra solo la columna: el reporte, el aporte o la sesión siguen. El hash de IP
de la auditoría queda fuera a propósito: la auditoría es append-only y solo registra al personal.
"""

from collections import Counter
from datetime import datetime, timedelta

from sqlalchemy import Engine, text

IP_HASH_TTL = timedelta(days=30)  # [H]
DEVICE_HASH_TTL = timedelta(days=90)  # [H]

_PURGES = {
    "reports_ip": "UPDATE reports.reports SET ip_hash = NULL"
    " WHERE ip_hash IS NOT NULL AND submitted_at < :ip_cut",
    "reports_device": "UPDATE reports.reports SET device_hash = NULL"
    " WHERE device_hash IS NOT NULL AND submitted_at < :device_cut",
    "validations_ip": "UPDATE validation.validations SET ip_hash = NULL"
    " WHERE ip_hash IS NOT NULL AND created_at < :ip_cut",
    "validations_device": "UPDATE validation.validations SET device_hash = NULL"
    " WHERE device_hash IS NOT NULL AND created_at < :device_cut",
    "sessions_ip": "UPDATE identity.sessions SET ip_hash = NULL"
    " WHERE ip_hash IS NOT NULL AND created_at < :ip_cut",
    # Las claves vencidas ya no protegen nada (reportes y aportes).
    "idempotency_keys": "DELETE FROM shared.idempotency_keys WHERE expires_at < :now",
}


def purge_pseudonyms(engine: Engine, now: datetime) -> Counter[str]:
    params = {"now": now, "ip_cut": now - IP_HASH_TTL, "device_cut": now - DEVICE_HASH_TTL}
    with engine.begin() as conn:
        return Counter(
            {name: conn.execute(text(sql), params).rowcount for name, sql in _PURGES.items()}
        )
