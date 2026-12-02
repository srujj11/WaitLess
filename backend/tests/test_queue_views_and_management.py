from datetime import UTC, datetime

import pytest

from waitless.common.clock import FakeClock
from waitless.domain.errors import ForbiddenError, ValidationError
from waitless.domain.models import QueueStatus, TokenStatus
from waitless.domain.service import QueueService
from waitless.repositories.memory import InMemoryRepository


def _setup() -> tuple[QueueService, FakeClock]:
    clock = FakeClock(datetime(2026, 12, 2, 4, 30, tzinfo=UTC))
    repo = InMemoryRepository()
    return QueueService(repo, clock), clock


def test_create_list_update_and_set_queue_status() -> None:
    service, _ = _setup()
    q = service.create_queue(
        owner_id="staff-1",
        name="Dr. Rao",
        org_name="City Clinic",
        prefix="a",
        default_service_minutes=6,
    )
    assert q.prefix == "A"
    assert q.status == QueueStatus.OPEN
    assert [item.queue_id for item in service.list_my_queues("staff-1")] == [q.queue_id]

    paused = service.set_queue_status(q.queue_id, "staff-1", QueueStatus.PAUSED)
    assert paused.status == QueueStatus.PAUSED

    updated = service.update_queue(
        q.queue_id,
        "staff-1",
        name="Dr. Rao (Morning)",
        max_waiting=50,
    )
    assert updated.name == "Dr. Rao (Morning)"
    assert updated.max_waiting == 50


def test_queue_management_validates_inputs_and_owner() -> None:
    service, _ = _setup()
    with pytest.raises(ValidationError):
        service.create_queue("staff-1", "Clinic", "Org", prefix="1234")
    with pytest.raises(ValidationError):
        service.create_queue("staff-1", "Clinic", "Org", default_service_minutes=0)

    q = service.create_queue("staff-1", "Clinic", "Org")
    with pytest.raises(ForbiddenError):
        service.set_queue_status(q.queue_id, "other-staff", QueueStatus.CLOSED)
    with pytest.raises(ForbiddenError):
        service.update_queue(q.queue_id, "other-staff", name="Hijacked")


def test_queue_status_token_status_and_today_summary_views() -> None:
    service, clock = _setup()
    q = service.create_queue("staff-1", "Dr. Rao", "City Clinic", prefix="A")

    t1 = service.join_queue("q" if False else q.queue_id, "Asha").token
    t2 = service.join_queue(q.queue_id, "Bala").token
    t3 = service.join_queue(q.queue_id, "Cara").token
    t4 = service.join_queue(q.queue_id, "Dev", is_priority=True).token

    # Call and serve t4 (priority) for 4 minutes -> completes
    clock.advance(minutes=1)
    service.call_next(q.queue_id, "staff-1")
    clock.advance(minutes=1)
    service.start_serving(t4.token_id, "staff-1")
    clock.advance(minutes=4)
    service.complete(t4.token_id, "staff-1")

    # Call t1 -> now CALLED, t2 -> position 1, t3 -> position 2 (after t3 cancels, only t2 waits)
    service.cancel(t3.token_id)
    service.call_next(q.queue_id, "staff-1")

    q_view = service.get_queue_status(q.queue_id)
    assert q_view.now_serving == "A-001"
    assert q_view.now_serving_status == TokenStatus.CALLED
    assert q_view.next_up == ["A-002"]
    assert q_view.waiting_count == 1
    assert q_view.average_service_minutes == 4.0
    assert q_view.estimated_wait_minutes == 8  # 1 called + 1 waiting ahead of new joiner

    t1_view = service.get_token_status(t1.token_id)
    assert t1_view.position == 0
    assert t1_view.estimated_wait_minutes == 0
    assert t1_view.is_your_turn is True

    t2_view = service.get_token_status(t2.token_id)
    assert t2_view.position == 1
    assert t2_view.estimated_wait_minutes == 4
    assert t2_view.is_your_turn is False

    staff_tokens = service.list_today_tokens(q.queue_id, "staff-1")
    assert [t.number for t in staff_tokens] == [1, 2, 3, 4]

    summary = service.get_today_summary(q.queue_id, "staff-1")
    assert summary.served == 1
    assert summary.called == 1
    assert summary.waiting == 1
    assert summary.cancelled == 1
    assert summary.skipped == 0
    assert summary.total == 4
    assert summary.average_service_minutes == 4.0


def test_staff_views_reject_wrong_owner() -> None:
    service, _ = _setup()
    q = service.create_queue("staff-1", "Dr. Rao", "City Clinic")
    with pytest.raises(ForbiddenError):
        service.list_today_tokens(q.queue_id, "stranger")
    with pytest.raises(ForbiddenError):
        service.get_today_summary(q.queue_id, "stranger")
