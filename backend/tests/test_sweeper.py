"""Tests for auto no-show sweeper grace period, paused queues, and idempotency."""

from datetime import UTC, datetime

from waitless.common.clock import FakeClock
from waitless.common.wiring import reset_memory_repo, wire
from waitless.domain.errors import ConflictError
from waitless.domain.models import QueueStatus, TokenStatus
from waitless.handlers.sweeper import lambda_handler
from waitless.repositories.memory import InMemoryRepository


class _RecordingBroadcaster:
    def __init__(self) -> None:
        self.events: list[tuple[str, str]] = []

    def broadcast_queue_update(self, queue_id: str, reason: str) -> None:
        self.events.append((queue_id, reason))


def test_sweeper_skips_only_after_strict_grace_limit_and_respects_paused_and_serving() -> None:
    clock = FakeClock(datetime(2026, 5, 1, 9, 0, tzinfo=UTC))
    repo = InMemoryRepository()
    broadcaster = _RecordingBroadcaster()
    svc = wire(repo=repo, clock=clock, broadcaster=broadcaster)

    open_q = svc.create_queue("staff-1", "OPD", "Clinic", grace_minutes=5)
    paused_q = svc.create_queue("staff-1", "Lab", "Clinic", grace_minutes=5)
    serving_q = svc.create_queue("staff-1", "X-Ray", "Clinic", grace_minutes=5)

    svc.join_queue(open_q.queue_id, "Ananya")
    svc.join_queue(paused_q.queue_id, "Bala")
    svc.join_queue(serving_q.queue_id, "Chitra")

    t_open = svc.call_next(open_q.queue_id, "staff-1")
    t_paused = svc.call_next(paused_q.queue_id, "staff-1")
    t_serving = svc.call_next(serving_q.queue_id, "staff-1")
    assert t_open and t_paused and t_serving

    svc.set_queue_status(paused_q.queue_id, "staff-1", QueueStatus.PAUSED)
    svc.start_serving(t_serving.token_id, "staff-1")
    broadcaster.events.clear()

    # Exactly 5 minutes (at the limit) -> must NOT skip
    clock.advance(minutes=5)
    assert svc.sweep_expired_called_tokens() == []
    assert repo.get_token(t_open.token_id).status == TokenStatus.CALLED  # type: ignore[union-attr]

    # 1 second over -> skips open_q token only, ignores paused_q and serving_q
    clock.advance(seconds=1)
    skipped = svc.sweep_expired_called_tokens()
    assert [t.token_id for t in skipped] == [t_open.token_id]
    assert repo.get_token(t_open.token_id).status == TokenStatus.SKIPPED  # type: ignore[union-attr]
    assert repo.get_token(t_paused.token_id).status == TokenStatus.CALLED  # type: ignore[union-attr]
    assert repo.get_token(t_serving.token_id).status == TokenStatus.SERVING  # type: ignore[union-attr]
    assert broadcaster.events == [(open_q.queue_id, "token_auto_skipped")]

    # Idempotent re-run skips nothing else
    assert svc.sweep_expired_called_tokens() == []


def test_sweeper_handles_concurrent_conflict_and_lambda_handler(monkeypatch) -> None:
    monkeypatch.setenv("STORAGE_BACKEND", "memory")
    reset_memory_repo()
    svc = wire(clock=FakeClock(datetime(2026, 5, 1, 9, 0, tzinfo=UTC)))
    queue = svc.create_queue("staff-1", "Desk", "Clinic", grace_minutes=5)
    svc.join_queue(queue.queue_id, "Dev")
    called = svc.call_next(queue.queue_id, "staff-1")
    assert called is not None

    # Simulate concurrent state change throwing ConflictError during transition
    class _RacyRepo(InMemoryRepository):
        def save_token(self, token, expected_status=None):
            if expected_status == TokenStatus.CALLED and token.status == TokenStatus.SKIPPED:
                raise ConflictError("Already started serving")
            super().save_token(token, expected_status=expected_status)

    clock = FakeClock(datetime(2026, 5, 1, 9, 0, tzinfo=UTC))
    racy_repo = _RacyRepo()
    racy_svc = wire(repo=racy_repo, clock=clock)
    q2 = racy_svc.create_queue("staff-1", "Desk 2", "Clinic", grace_minutes=5)
    racy_svc.join_queue(q2.queue_id, "Esha")
    racy_svc.call_next(q2.queue_id, "staff-1")
    clock.advance(minutes=10)
    assert racy_svc.sweep_expired_called_tokens() == []

    # Verify lambda_handler entrypoint
    res = lambda_handler({}, None)
    assert res["skippedCount"] == 0
    assert res["skippedTokenIds"] == []
