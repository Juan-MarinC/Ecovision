"""Intervención mínima (DOMAIN_MODEL §2.4, §3.3, RN-18..20). Python puro."""

from enum import StrEnum

from ecovision.shared.kernel import DomainError, InvalidStatusTransition, NotFoundError

MAX_RESPONSIBLE = 200
MAX_OBSERVATIONS = 2000
# RN-18: estados del punto crítico que admiten intervenciones (en paralelo, [H]).
POINT_STATUSES_OPEN = frozenset({"CONFIRMED", "IN_INTERVENTION"})


class InterventionNotFound(NotFoundError):
    code = "NOT_FOUND"


class InvalidIntervention(DomainError):
    code = "INVALID_INTERVENTION"


class MissingAfterPhoto(DomainError):
    code = "MISSING_AFTER_PHOTO"


class InterventionStatus(StrEnum):
    PLANNED = "PLANNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class InterventionAction(StrEnum):
    START = "START"
    COMPLETE = "COMPLETE"
    CANCEL = "CANCEL"


class Phase(StrEnum):
    BEFORE = "BEFORE"
    AFTER = "AFTER"


S, A = InterventionStatus, InterventionAction
_TRANSITIONS: dict[tuple[InterventionStatus, InterventionAction], InterventionStatus] = {
    (S.PLANNED, A.START): S.IN_PROGRESS,
    (S.IN_PROGRESS, A.COMPLETE): S.COMPLETED,
    (S.PLANNED, A.CANCEL): S.CANCELLED,
    (S.IN_PROGRESS, A.CANCEL): S.CANCELLED,
}
ACCEPTS_PHOTOS = frozenset({S.PLANNED, S.IN_PROGRESS})


def next_status(current: InterventionStatus, action: InterventionAction) -> InterventionStatus:
    try:
        return _TRANSITIONS[current, action]
    except KeyError:
        raise InvalidStatusTransition(
            f"No se puede aplicar {action.value} a una intervención en estado {current.value}"
        ) from None


def clean_text(raw: str | None, limit: int, field: str) -> str | None:
    text = (raw or "").strip()
    if len(text) > limit:
        raise InvalidIntervention(f"{field} admite como máximo {limit} caracteres")
    return text or None
