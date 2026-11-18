"""Intervenciones y verificación de limpieza con dobles en memoria (RN-12, RN-18, RN-19)."""

from dataclasses import dataclass, field, replace
from typing import Any
from uuid import UUID, uuid4

import pytest

from ecovision.modules.interventions.application.use_cases import (
    AddInterventionPhoto,
    ChangeInterventionStatus,
    InterventionState,
    NewIntervention,
    RegisterIntervention,
)
from ecovision.modules.interventions.domain.model import (
    InterventionAction as A,
)
from ecovision.modules.interventions.domain.model import (
    InterventionStatus as S,
)
from ecovision.modules.interventions.domain.model import (
    InvalidIntervention,
    MissingAfterPhoto,
    Phase,
)
from ecovision.modules.monitoring.application.use_cases import PointState, VerifyCleanup
from ecovision.modules.monitoring.domain.model import (
    CleanupDecision,
    CriticalPointStatus,
    InvalidVerification,
)
from ecovision.shared.kernel import InvalidStatusTransition, VersionConflict
from tests.unit.test_moderation import Audit, Clock, PointRepo


@dataclass
class Repo:
    states: dict[UUID, InterventionState] = field(default_factory=dict)
    photos: dict[UUID, list[Phase]] = field(default_factory=dict)
    in_progress_elsewhere: int = 0
    added: list[NewIntervention] = field(default_factory=list)

    def organization_active(self, organization_id: UUID) -> bool:
        return False

    def add(self, new: NewIntervention) -> None:
        self.added.append(new)

    def get_for_update(self, intervention_id: UUID) -> InterventionState | None:
        return self.states.get(intervention_id)

    def change_status(self, *, state: InterventionState, to_status: S, **kw: Any) -> int:
        self.states[state.id] = replace(state, status=to_status, version=state.version + 1)
        return state.version + 1

    def others_in_progress(self, point_id: UUID, exclude: UUID) -> int:
        return self.in_progress_elsewhere

    def photo_count(self, intervention_id: UUID) -> tuple[int, int]:
        phases = self.photos.get(intervention_id, [])
        return len(phases), phases.count(Phase.AFTER)

    def add_photo(self, intervention_id: UUID, media_id: UUID, phase: Phase, now: Any) -> None:
        self.photos.setdefault(intervention_id, []).append(phase)


@dataclass
class Gate:
    status: str | None = "CONFIRMED"
    calls: list[str] = field(default_factory=list)

    def status_of(self, point_id: UUID) -> str | None:
        return self.status

    def start_cleanup(self, point_id: UUID, actor_id: UUID) -> None:
        self.calls.append("start")

    def finish_cleanup(self, point_id: UUID, actor_id: UUID) -> None:
        self.calls.append("finish")

    def cancel_cleanup(self, point_id: UUID, actor_id: UUID) -> None:
        self.calls.append("cancel")


def state(status: S = S.PLANNED) -> InterventionState:
    return InterventionState(uuid4(), uuid4(), None, status, 1)


def register(gate: Gate, **kw: Any) -> UUID:
    args: dict[str, Any] = {
        "point_id": uuid4(),
        "organization_id": None,
        "responsible_name": "Junta de Acción Comunal",
        "planned_date": None,
        "observations": None,
        "actor_id": uuid4(),
    } | kw
    return RegisterIntervention(Repo(), gate, Audit(), Clock()).execute(**args)


def test_register_requires_open_point_and_a_responsible() -> None:
    register(Gate("IN_INTERVENTION"))  # RN-18: en paralelo se permite
    for closed in ("CLEANUP_PENDING_VERIFICATION", "RESOLVED"):
        with pytest.raises(InvalidStatusTransition):
            register(Gate(closed))
    with pytest.raises(InvalidIntervention):
        register(Gate(), responsible_name="   ")
    with pytest.raises(InvalidIntervention):  # organización inexistente o deshabilitada
        register(Gate(), organization_id=uuid4(), responsible_name=None)


def change(repo: Repo, gate: Gate, s: InterventionState, action: A) -> S:
    return ChangeInterventionStatus(repo, gate, Audit(), Clock()).execute(
        s, action, actor_id=uuid4()
    )[0]


def test_start_moves_a_confirmed_point_and_complete_needs_an_after_photo() -> None:
    repo, gate, s = Repo(), Gate(), state()
    repo.states[s.id] = s
    assert change(repo, gate, s, A.START) is S.IN_PROGRESS
    assert gate.calls == ["start"]

    started, gate.status = repo.states[s.id], "IN_INTERVENTION"
    with pytest.raises(MissingAfterPhoto):  # RN-19
        change(repo, gate, started, A.COMPLETE)
    repo.photos[s.id] = [Phase.BEFORE, Phase.AFTER]
    assert change(repo, gate, started, A.COMPLETE) is S.COMPLETED
    assert gate.calls == ["start", "finish"]


def test_parallel_interventions_only_the_last_one_moves_the_point() -> None:
    repo, gate = Repo(in_progress_elsewhere=1), Gate("IN_INTERVENTION")
    s = state(S.IN_PROGRESS)
    assert change(repo, gate, s, A.CANCEL) is S.CANCELLED
    assert gate.calls == []  # otra sigue en curso: el punto sigue "En limpieza"
    repo.in_progress_elsewhere = 0
    change(repo, gate, state(S.IN_PROGRESS), A.CANCEL)
    assert gate.calls == ["cancel"]
    change(repo, gate, state(S.PLANNED), A.CANCEL)  # cancelar una planificada no toca el punto
    assert gate.calls == ["cancel"]


def test_start_is_refused_when_the_point_is_no_longer_open() -> None:
    with pytest.raises(InvalidStatusTransition):
        change(Repo(), Gate("CLEANUP_PENDING_VERIFICATION"), state(), A.START)
    with pytest.raises(InvalidStatusTransition):
        change(Repo(), Gate(), state(S.COMPLETED), A.CANCEL)


def test_photos_only_while_the_intervention_is_open() -> None:
    class Photos:
        def store(self, raw: bytes) -> UUID:
            return uuid4()

    use_case = AddInterventionPhoto(Repo(), Photos(), Audit(), Clock())
    use_case.execute(state(S.IN_PROGRESS), b"x", Phase.AFTER, actor_id=uuid4())
    with pytest.raises(InvalidStatusTransition):
        use_case.execute(state(S.COMPLETED), b"x", Phase.AFTER, actor_id=uuid4())


# --- Verificación de limpieza (RN-12) -----------------------------------------------------------


@dataclass
class Evidence:
    after: set[UUID]
    point: UUID | None = None

    def after_photo_ids(self, point_id: UUID) -> set[UUID]:
        return self.after

    def point_of(self, intervention_id: UUID) -> UUID | None:
        return self.point


class VerifyRepo(PointRepo):
    def add_verification(self, **kw: Any) -> None:
        self.history.append((None, CriticalPointStatus.RESOLVED, "verification"))


def verify(
    decision: CleanupDecision, evidence: str, notes: str | None = None, version: int = 3
) -> PointState:
    """`evidence`: "after" (foto de después del punto), "foreign" (foto ajena) o "none"."""
    pid, photo = uuid4(), uuid4()
    repo = VerifyRepo(
        {pid: PointState(pid, "PC-1", CriticalPointStatus.CLEANUP_PENDING_VERIFICATION, 0, 3)}
    )
    ids = {"after": [photo], "foreign": [uuid4()], "none": []}[evidence]
    return VerifyCleanup(repo, Evidence({photo}), Audit(), Clock()).execute(
        pid,
        decision,
        evidence=ids,
        intervention_id=None,
        notes=notes,
        actor_id=uuid4(),
        expected_version=version,
    )


def test_cleanup_approval_needs_after_photos_of_this_point() -> None:
    assert verify(CleanupDecision.APPROVED, "after").status is CriticalPointStatus.RESOLVED
    for evidence in ("none", "foreign"):
        with pytest.raises(InvalidVerification):
            verify(CleanupDecision.APPROVED, evidence)
    with pytest.raises(VersionConflict):
        verify(CleanupDecision.APPROVED, "after", version=2)


def test_cleanup_rejection_needs_a_reason_and_returns_to_confirmed() -> None:
    with pytest.raises(InvalidVerification):
        verify(CleanupDecision.REJECTED, "none")
    rejected = verify(CleanupDecision.REJECTED, "none", notes="Aún quedan escombros")
    assert rejected.status is CriticalPointStatus.CONFIRMED
