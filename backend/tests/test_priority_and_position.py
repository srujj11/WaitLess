from datetime import UTC, datetime

from waitless.common.clock import FakeClock
from waitless.domain.models import Queue
from waitless.domain.service import QueueService, ordered_waiting_tokens
from waitless.repositories.memory import InMemoryRepository


def _setup() -> tuple[QueueService, InMemoryRepository]:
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
    return QueueService(repo, clock), repo


def test_priority_token_jumps_ahead_of_normal_waiting_tokens() -> None:
    service, repo = _setup()
    t1 = service.join_queue("q-1", "One").token
    t2 = service.join_queue("q-1", "Two").token
    t3 = service.join_queue("q-1", "Three").token
    p4 = service.join_queue("q-1", "Four Priority", is_priority=True)

    assert p4.position == 1
    assert service.get_position(t1) == 2
    assert service.get_position(t2) == 3
    assert service.get_position(t3) == 4

    ordered = ordered_waiting_tokens(repo.list_tokens("q-1", t1.queue_date))
    assert [t.number for t in ordered] == [4, 1, 2, 3]

    called = service.call_next("q-1", "staff-1")
    assert called is not None
    assert called.number == 4
    assert service.get_position(called) == 0
    assert service.get_position(t1) == 1


def test_multiple_priority_tokens_preserve_fifo_number_order() -> None:
    service, _ = _setup()
    n1 = service.join_queue("q-1", "Normal 1").token
    p2 = service.join_queue("q-1", "Priority 2", is_priority=True).token
    p3 = service.join_queue("q-1", "Priority 3", is_priority=True)

    assert p3.position == 2
    assert service.get_position(p2) == 1
    assert service.get_position(n1) == 3

    first = service.call_next("q-1", "staff-1")
    assert first is not None and first.number == 2
    service.start_serving(first.token_id, "staff-1")
    service.complete(first.token_id, "staff-1")

    second = service.call_next("q-1", "staff-1")
    assert second is not None and second.number == 3


def test_priority_token_never_displaces_active_called_or_serving_token() -> None:
    service, _ = _setup()
    t1 = service.join_queue("q-1", "Normal 1").token
    called_t1 = service.call_next("q-1", "staff-1")
    assert called_t1 is not None and called_t1.token_id == t1.token_id
    serving_t1 = service.start_serving(t1.token_id, "staff-1")

    p2 = service.join_queue("q-1", "Priority 2", is_priority=True)
    assert service.get_position(serving_t1) == 0
    assert p2.position == 1
