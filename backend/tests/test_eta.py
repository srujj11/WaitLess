from datetime import UTC, datetime, timedelta

from waitless.common.clock import FakeClock
from waitless.domain.eta import average_service_minutes, estimate_wait_minutes
from waitless.domain.models import Queue, Token, TokenStatus, display_code
from waitless.domain.service import QueueService
from waitless.repositories.memory import InMemoryRepository


def _make_queue(default_minutes: int = 5) -> Queue:
    return Queue(
        queue_id="q-1",
        owner_id="staff-1",
        name="Dr. Rao",
        org_name="City Clinic",
        prefix="A",
        default_service_minutes=default_minutes,
        created_at=datetime(2026, 12, 2, 4, 30, tzinfo=UTC),
    )


def _completed_token(number: int, duration_minutes: float, end_offset_min: int) -> Token:
    base = datetime(2026, 12, 2, 5, 0, tzinfo=UTC)
    completed_at = base + timedelta(minutes=end_offset_min)
    started_at = completed_at - timedelta(minutes=duration_minutes)
    return Token(
        token_id=f"tok-{number}",
        queue_id="q-1",
        queue_date="2026-12-02",
        number=number,
        display_code=display_code("A", number),
        visitor_name=f"Visitor {number}",
        status=TokenStatus.COMPLETED,
        created_at=started_at - timedelta(minutes=2),
        called_at=started_at - timedelta(minutes=1),
        started_at=started_at,
        completed_at=completed_at,
    )


def test_average_service_minutes_falls_back_to_queue_default_when_no_data() -> None:
    queue = _make_queue(default_minutes=7)
    assert average_service_minutes(queue, []) == 7.0


def test_average_service_minutes_handles_few_samples_and_ignores_incomplete() -> None:
    queue = _make_queue()
    incomplete = Token(
        token_id="tok-w",
        queue_id="q-1",
        queue_date="2026-12-02",
        number=99,
        display_code="A-099",
        visitor_name="Waiting",
        status=TokenStatus.WAITING,
        created_at=queue.created_at,
    )
    samples = [_completed_token(1, 4.0, 10), _completed_token(2, 6.0, 20), incomplete]
    assert average_service_minutes(queue, samples) == 5.0


def test_average_service_minutes_uses_only_last_10_completed_tokens() -> None:
    queue = _make_queue()
    # First 5 tokens took 20 minutes; latest 10 tokens took 4 minutes each
    old = [_completed_token(i, 20.0, i * 5) for i in range(1, 6)]
    recent = [_completed_token(i, 4.0, 100 + i * 5) for i in range(6, 16)]
    assert average_service_minutes(queue, old + recent) == 4.0


def test_average_service_minutes_resists_90_minute_outlier() -> None:
    queue = _make_queue()
    normal = [_completed_token(i, 5.0, i * 10) for i in range(1, 6)]
    outlier = _completed_token(6, 90.0, 150)
    assert average_service_minutes(queue, normal + [outlier]) == 5.0


def test_estimate_wait_minutes_handles_position_zero_and_rounding() -> None:
    assert estimate_wait_minutes(0, 5.0) == 0
    assert estimate_wait_minutes(1, 5.0) == 0
    assert estimate_wait_minutes(1, 5.0, has_active_token=True) == 5
    assert estimate_wait_minutes(3, 4.2) == 9  # 2 * 4.2 = 8.4 -> ceil = 9


def test_join_queue_returns_eta_accounting_for_active_and_waiting_tokens() -> None:
    clock = FakeClock(datetime(2026, 12, 2, 5, 0, tzinfo=UTC))
    repo = InMemoryRepository()
    repo.save_queue(_make_queue(default_minutes=6))
    service = QueueService(repo, clock)

    first = service.join_queue("q-1", "Asha")
    assert first.position == 1
    assert first.estimated_wait_minutes == 0

    service.call_next("q-1", "staff-1")
    second = service.join_queue("q-1", "Bala")
    assert second.position == 1
    assert second.estimated_wait_minutes == 6  # 1 person currently CALLED

    third = service.join_queue("q-1", "Cara")
    assert third.position == 2
    assert third.estimated_wait_minutes == 12
