"""Punto crítico (DOMAIN_MODEL §2.2, §3.2): un lugar confirmado por moderación. Python puro."""

from dataclasses import dataclass
from enum import StrEnum

from ecovision.shared.kernel import DomainError, InvalidStatusTransition

MAX_NOTES = 2000


class InvalidVerification(DomainError):
    code = "INVALID_VERIFICATION"


class CleanupDecision(StrEnum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class CriticalPointStatus(StrEnum):
    CONFIRMED = "CONFIRMED"
    IN_INTERVENTION = "IN_INTERVENTION"
    CLEANUP_PENDING_VERIFICATION = "CLEANUP_PENDING_VERIFICATION"
    RESOLVED = "RESOLVED"


class CriticalPointEvent(StrEnum):
    START_INTERVENTION = "START_INTERVENTION"
    COMPLETE_INTERVENTION = "COMPLETE_INTERVENTION"
    CANCEL_INTERVENTION = "CANCEL_INTERVENTION"
    CLEANUP_APPROVED = "CLEANUP_APPROVED"
    CLEANUP_REJECTED = "CLEANUP_REJECTED"
    REOPEN = "REOPEN"


S, E = CriticalPointStatus, CriticalPointEvent
# Única fuente de verdad de las transiciones permitidas (§3.2).
_TRANSITIONS: dict[tuple[CriticalPointStatus, CriticalPointEvent], CriticalPointStatus] = {
    (S.CONFIRMED, E.START_INTERVENTION): S.IN_INTERVENTION,
    (S.IN_INTERVENTION, E.COMPLETE_INTERVENTION): S.CLEANUP_PENDING_VERIFICATION,
    (S.IN_INTERVENTION, E.CANCEL_INTERVENTION): S.CONFIRMED,
    (S.CLEANUP_PENDING_VERIFICATION, E.CLEANUP_APPROVED): S.RESOLVED,  # RN-12
    (S.CLEANUP_PENDING_VERIFICATION, E.CLEANUP_REJECTED): S.CONFIRMED,
    (S.RESOLVED, E.REOPEN): S.CONFIRMED,  # RN-11: reincidencia
}


def next_status(current: CriticalPointStatus, event: CriticalPointEvent) -> CriticalPointStatus:
    try:
        return _TRANSITIONS[current, event]
    except KeyError:
        raise InvalidStatusTransition(
            f"No se puede aplicar {event.value} a un punto en estado {current.value}"
        ) from None


def recurrence_after(current: int, event: CriticalPointEvent) -> int:
    """La reincidencia solo crece al reabrir un punto solucionado; nunca disminuye."""
    return current + 1 if event is CriticalPointEvent.REOPEN else current


@dataclass(frozen=True, slots=True)
class PublicStatus:
    code: str
    label: str
    color: str


# Proyección pública (§3.4): color + texto, nunca solo color.
PUBLIC_STATUS = {
    S.CONFIRMED: PublicStatus("CONFIRMED", "Problema confirmado", "red"),
    S.IN_INTERVENTION: PublicStatus("IN_CLEANUP", "En limpieza", "blue"),
    S.CLEANUP_PENDING_VERIFICATION: PublicStatus(
        "CLEANUP_TO_VERIFY", "Limpieza por verificar", "blue"
    ),
    S.RESOLVED: PublicStatus("RESOLVED", "Limpieza verificada", "green"),
}
