"""Moderación y puntos críticos con dobles en memoria: máquinas de estado, RN-07, RN-10, RN-11."""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import pytest

from ecovision.modules.monitoring.application.use_cases import (
    ApplyPointEvent,
    EnsureLinkable,
    NearbyPoint,
    PointState,
)
from ecovision.modules.monitoring.domain.model import (
    CriticalPointEvent as E,
)
from ecovision.modules.monitoring.domain.model import (
    CriticalPointStatus as S,
)
from ecovision.modules.monitoring.domain.model import (
    next_status,
    recurrence_after,
)
from ecovision.modules.reports.application.ports import DecisionRecord, ModerationView
from ecovision.modules.reports.application.use_cases import DecideReport, DecisionCommand
from ecovision.modules.reports.domain.model import (
    Decision,
    InvalidReport,
    PointMode,
    RejectReason,
    ReportStatus,
    decided_status,
)
from ecovision.shared.kernel import InvalidStatusTransition, VersionConflict

NOW = datetime(2026, 11, 17, tzinfo=UTC)


class Clock:
    def now(self) -> datetime:
        return NOW


# --- Punto crítico ------------------------------------------------------------------------------


def test_critical_point_lifecycle_and_recurrence() -> None:
    s = S.CONFIRMED
    for event in (E.START_INTERVENTION, E.COMPLETE_INTERVENTION, E.CLEANUP_APPROVED):
        s = next_status(s, event)
    assert s is S.RESOLVED
    assert next_status(s, E.REOPEN) is S.CONFIRMED
    assert recurrence_after(2, E.REOPEN) == 3
    assert recurrence_after(2, E.CLEANUP_REJECTED) == 2
    assert next_status(S.CLEANUP_PENDING_VERIFICATION, E.CLEANUP_REJECTED) is S.CONFIRMED


@pytest.mark.parametrize(
    ("status", "event"),
    [
        (S.CONFIRMED, E.CLEANUP_APPROVED),  # RN-12: no se resuelve sin limpieza verificada
        (S.CONFIRMED, E.REOPEN),
        (S.RESOLVED, E.START_INTERVENTION),
        (S.IN_INTERVENTION, E.CLEANUP_APPROVED),
    ],
)
def test_invalid_point_transitions(status: S, event: E) -> None:
    with pytest.raises(InvalidStatusTransition):
        next_status(status, event)


@dataclass
class PointRepo:
    points: dict[UUID, PointState] = field(default_factory=dict)
    history: list[tuple[S | None, S, str | None]] = field(default_factory=list)

    def code_exists(self, code: str) -> bool:
        return False

    def add(self, **kw: Any) -> None:
        raise NotImplementedError

    def get_for_update(self, point_id: UUID) -> PointState | None:
        return self.points.get(point_id)

    def change_status(
        self,
        *,
        point: PointState,
        to_status: S,
        recurrence: int,
        now: datetime,
        actor_id: UUID | None,
        reason_code: str | None,
    ) -> int:
        self.points[point.id] = replace(
            point, status=to_status, recurrence_count=recurrence, version=point.version + 1
        )
        self.history.append((point.status, to_status, reason_code))
        return point.version + 1

    def nearby(self, lat: float, lon: float, radius_m: float) -> list[NearbyPoint]:
        return []


def test_reopen_counts_recurrence_and_resolved_points_cannot_be_linked() -> None:
    pid = uuid4()
    repo = PointRepo({pid: PointState(pid, "PC-00000000", S.RESOLVED, 0, 4)})
    with pytest.raises(InvalidStatusTransition):
        EnsureLinkable(repo).execute(pid)
    with pytest.raises(VersionConflict):
        ApplyPointEvent(repo, Clock()).execute(pid, E.REOPEN, actor_id=None, expected_version=3)
    state = ApplyPointEvent(repo, Clock()).execute(pid, E.REOPEN, actor_id=uuid4())
    assert (state.status, state.recurrence_count, state.version) == (S.CONFIRMED, 1, 5)
    EnsureLinkable(repo).execute(pid)  # ya confirmado de nuevo: se puede vincular


# --- Decisiones de moderación -------------------------------------------------------------------


def test_decision_table() -> None:
    R = ReportStatus
    assert decided_status(R.RECEIVED, Decision.REVIEW) is R.UNDER_REVIEW
    assert decided_status(R.UNDER_REVIEW, Decision.REQUEST_INFO) is R.NEEDS_INFO
    assert decided_status(R.NEEDS_INFO, Decision.REJECT) is R.REJECTED
    for status in (R.ACCEPTED, R.REJECTED, R.DUPLICATE):  # estados terminales
        for decision in Decision:
            with pytest.raises(InvalidStatusTransition):
                decided_status(status, decision)
    with pytest.raises(InvalidStatusTransition):  # en NEEDS_INFO se espera al ciudadano
        decided_status(R.NEEDS_INFO, Decision.ACCEPT)


@dataclass
class ReportRepo:
    views: dict[UUID, ModerationView] = field(default_factory=dict)
    duplicate_of: dict[UUID, UUID] = field(default_factory=dict)
    applied: list[DecisionRecord] = field(default_factory=list)

    def moderation_view(self, report_id: UUID) -> ModerationView | None:
        return self.views.get(report_id)

    def duplicate_root(self, report_id: UUID) -> tuple[UUID, ReportStatus] | None:
        if report_id not in self.views:
            return None
        while report_id in self.duplicate_of:
            report_id = self.duplicate_of[report_id]
        return report_id, self.views[report_id].status

    def apply_decision(self, record: DecisionRecord) -> int:
        self.applied.append(record)
        return record.expected_version + 1


@dataclass
class Points:
    calls: list[tuple[str, UUID | None]] = field(default_factory=list)
    new_id: UUID = field(default_factory=uuid4)

    def open(self, view: ModerationView, actor_id: UUID) -> UUID:
        self.calls.append(("open", None))
        return self.new_id

    def link(self, point_id: UUID) -> None:
        self.calls.append(("link", point_id))

    def reopen(self, point_id: UUID, actor_id: UUID) -> None:
        self.calls.append(("reopen", point_id))


@dataclass
class Audit:
    actions: list[str] = field(default_factory=list)

    def record(self, *, action: str, **kw: Any) -> None:
        self.actions.append(action)


def view(status: ReportStatus = ReportStatus.UNDER_REVIEW, version: int = 2) -> ModerationView:
    return ModerationView(uuid4(), "EV-00000000", status, version, uuid4(), 6.3, -75.6, 6.3, -75.6)


def decide(repo: ReportRepo, points: Points | None = None) -> tuple[DecideReport, Points, Audit]:
    points, audit = points or Points(), Audit()
    return DecideReport(repo, points, audit, Clock()), points, audit


def cmd(v: ModerationView, decision: Decision, **kw: Any) -> DecisionCommand:
    return DecisionCommand(v.id, v.version, decision, uuid4(), **kw)


def test_accept_opens_links_or_reopens_a_point_and_audits() -> None:
    for mode, expected in ((None, "open"), (PointMode.LINK, "link"), (PointMode.REOPEN, "reopen")):
        v = view()
        repo = ReportRepo({v.id: v})
        use_case, points, audit = decide(repo)
        pid = None if mode is None else uuid4()
        status, version = use_case.execute(cmd(v, Decision.ACCEPT, point_mode=mode, point_id=pid))
        assert (status, version) == (ReportStatus.ACCEPTED, 3)
        assert points.calls[0][0] == expected
        assert repo.applied[0].critical_point_id == (pid or points.new_id)
        assert audit.actions == ["REPORT_ACCEPT"]


def test_stale_version_is_rejected_before_any_side_effect() -> None:
    v = view(version=5)
    repo = ReportRepo({v.id: v})
    use_case, points, audit = decide(repo)
    with pytest.raises(VersionConflict):
        use_case.execute(DecisionCommand(v.id, 4, Decision.ACCEPT, uuid4()))
    assert (repo.applied, points.calls, audit.actions) == ([], [], [])


def test_reject_needs_reason_and_request_info_needs_message() -> None:
    v = view()
    repo = ReportRepo({v.id: v})
    use_case, _, _ = decide(repo)
    with pytest.raises(InvalidReport):
        use_case.execute(cmd(v, Decision.REJECT))
    with pytest.raises(InvalidReport):
        use_case.execute(cmd(v, Decision.REQUEST_INFO, message="   "))
    use_case.execute(cmd(v, Decision.REJECT, reason=RejectReason.SPAM))
    assert repo.applied[-1].reason_code == "SPAM"


def test_duplicate_points_to_the_chain_root_and_never_to_rejected_or_itself() -> None:
    root, middle, rejected, target = (
        view(ReportStatus.ACCEPTED),
        view(ReportStatus.DUPLICATE),
        view(ReportStatus.REJECTED),
        view(),
    )
    repo = ReportRepo({r.id: r for r in (root, middle, rejected, target)}, {middle.id: root.id})
    use_case, _, _ = decide(repo)
    for bad in (target.id, rejected.id, uuid4(), None):
        with pytest.raises(InvalidReport):
            use_case.execute(cmd(target, Decision.MARK_DUPLICATE, duplicate_of=bad))
    use_case.execute(cmd(target, Decision.MARK_DUPLICATE, duplicate_of=middle.id))
    assert repo.applied[-1].duplicate_of == root.id
