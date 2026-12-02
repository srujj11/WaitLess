from datetime import UTC, datetime

import pytest

from waitless.common.clock import FakeClock
from waitless.domain.errors import ForbiddenError, InvalidTransitionError, NotFoundError
from waitless.domain.models import Queue, TokenStatus
from waitless.domain.service import ALLOWED_TRANSITIONS, QueueService
from waitless.repositories.memory import InMemoryRepository


def _setup_service() -> tuple[QueueService, FakeClock, InMemoryRepository]:
    clock = FakeClock(datetime(2026, 12, 2, 4, 30, tzinfo=UTC))
    repo = InMemoryRepository()
    repo.save_queue(
        Queue(
            queue_id="q-1",
            owner_id="staff-1",
            name="Dr. Rao",
            org_name="City Clinic",
            prefix="A",
            created_at=clock.now(),
        )
    )
    return QueueService(repo, clock), clock, repo


def _token_in_status(
    service: QueueService,
    clock: FakeClock,
    status: TokenStatus,
) -> str:
    joined = service.join_queue("q-1", "Asha")
    tid = joined.token.token_id
    if status == TokenStatus.WAITING:
        return tid
    if status == TokenStatus.CANCELLED:
        service.cancel(tid)
        return tid
    clock.advance(minutes=1)
    service.call_next("q-1", "staff-1")
    if status == TokenStatus.CALLED:
        return tid
    if status == TokenStatus.SKIPPED:
        service.skip(tid, "staff-1")
        return tid
    clock.advance(minutes=1)
    service.start_serving(tid, "staff-1")
    if status == TokenStatus.SERVING:
        return tid
    clock.advance(minutes=4)
    service.complete(tid, "staff-1")
    return tid


def test_call_next_returns_none_when_empty() -> None:
    service, _, _ = _setup_service()
    assert service.call_next("q-1", "staff-1") is None


def test_happy_path_lifecycle_sets_timestamps() -> None:
    service, clock, _ = _setup_service()
    t = service.join_queue("q-1", "Asha").token

    clock.advance(minutes=2)
    called = service.call_next("q-1", "staff-1")
    assert called is not None
    assert called.status == TokenStatus.CALLED
    assert called.called_at == clock.now()

    clock.advance(minutes=1)
    serving = service.start_serving(t.token_id, "staff-1")
    assert serving.status == TokenStatus.SERVING
    assert serving.started_at == clock.now()

    clock.advance(minutes=5)
    done = service.complete(t.token_id, "staff-1")
    assert done.status == TokenStatus.COMPLETED
    assert done.completed_at == clock.now()


def test_skip_and_recall_updates_called_at() -> None:
    service, clock, _ = _setup_service()
    t = service.join_queue("q-1", "Asha").token

    clock.advance(minutes=1)
    first_call = service.call_next("q-1", "staff-1")
    assert first_call is not None

    clock.advance(minutes=5)
    skipped = service.skip(t.token_id, "staff-1")
    assert skipped.status == TokenStatus.SKIPPED

    clock.advance(minutes=2)
    recalled = service.recall(t.token_id, "staff-1")
    assert recalled.status == TokenStatus.CALLED
    assert recalled.called_at == clock.now()


def test_single_active_token_rule_blocks_second_call_or_recall() -> None:
    service, clock, _ = _setup_service()
    t1 = service.join_queue("q-1", "Asha").token
    t2 = service.join_queue("q-1", "Bala").token

    service.call_next("q-1", "staff-1")
    with pytest.raises(InvalidTransitionError):
        service.call_next("q-1", "staff-1")

    service.skip(t1.token_id, "staff-1")
    called_t2 = service.call_next("q-1", "staff-1")
    assert called_t2 is not None
    assert called_t2.token_id == t2.token_id

    # While t2 is CALLED/SERVING, t1 cannot be recalled
    with pytest.raises(InvalidTransitionError):
        service.recall(t1.token_id, "staff-1")


def test_staff_actions_enforce_owner_id() -> None:
    service, _, _ = _setup_service()
    t = service.join_queue("q-1", "Asha").token

    with pytest.raises(ForbiddenError):
        service.call_next("q-1", "other-staff")
    service.call_next("q-1", "staff-1")
    with pytest.raises(ForbiddenError):
        service.start_serving(t.token_id, "other-staff")


def test_unknown_token_raises_not_found() -> None:
    service, _, _ = _setup_service()
    with pytest.raises(NotFoundError):
        service.cancel("tok_missing")


@pytest.mark.parametrize(
    ("start_status", "action_name"),
    [
        (s, action)
        for s in TokenStatus
        for action, target in [
            ("start_serving", TokenStatus.SERVING),
            ("complete", TokenStatus.COMPLETED),
            ("skip", TokenStatus.SKIPPED),
            ("recall", TokenStatus.CALLED),
            ("cancel", TokenStatus.CANCELLED),
        ]
        if target not in ALLOWED_TRANSITIONS[s]
        # Note: WAITING -> CALLED is only via call_next, not recall
        or (s == TokenStatus.WAITING and action == "recall")
    ],
)
def test_invalid_transitions_raise_error(
    start_status: TokenStatus,
    action_name: str,
) -> None:
    service, clock, _ = _setup_service()
    tid = _token_in_status(service, clock, start_status)

    with pytest.raises(InvalidTransitionError):
        if action_name == "cancel":
            service.cancel(tid)
        else:
            getattr(service, action_name)(tid, "staff-1")
