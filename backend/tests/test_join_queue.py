from datetime import UTC, datetime

import pytest

from waitless.common.clock import FakeClock
from waitless.domain.errors import (
    NotFoundError,
    QueueClosedError,
    QueueFullError,
    ValidationError,
)
from waitless.domain.models import Queue, QueueStatus, TokenStatus
from waitless.domain.service import QueueService
from waitless.repositories.memory import InMemoryRepository


def _seed_queue(
    repo: InMemoryRepository,
    clock: FakeClock,
    *,
    status: QueueStatus = QueueStatus.OPEN,
    max_waiting: int = 100,
) -> Queue:
    queue = Queue(
        queue_id="q-clinic",
        owner_id="staff-1",
        name="Dr. Rao",
        org_name="City Clinic",
        prefix="A",
        status=status,
        max_waiting=max_waiting,
        created_at=clock.now(),
    )
    repo.save_queue(queue)
    return queue


def test_join_queue_happy_path_and_sequential_numbering() -> None:
    clock = FakeClock(datetime(2026, 12, 2, 4, 30, tzinfo=UTC))
    repo = InMemoryRepository()
    _seed_queue(repo, clock)
    service = QueueService(repo, clock)

    r1 = service.join_queue("q-clinic", "  Asha  ", "asha@example.com")
    r2 = service.join_queue("q-clinic", "Bala")
    r3 = service.join_queue("q-clinic", "Cara", "   ")

    assert [r1.token.number, r2.token.number, r3.token.number] == [1, 2, 3]
    assert [r1.token.display_code, r2.token.display_code, r3.token.display_code] == [
        "A-001",
        "A-002",
        "A-003",
    ]
    assert r1.token.visitor_name == "Asha"
    assert r1.token.visitor_email == "asha@example.com"
    assert r3.token.visitor_email is None
    assert r1.token.status == TokenStatus.WAITING
    assert [r1.position, r2.position, r3.position] == [1, 2, 3]
    assert len({r1.token.token_id, r2.token.token_id, r3.token.token_id}) == 3


def test_join_queue_restarts_numbering_on_new_local_day() -> None:
    clock = FakeClock(datetime(2026, 12, 2, 18, 25, tzinfo=UTC))  # 23:55 IST Dec 2
    repo = InMemoryRepository()
    _seed_queue(repo, clock)
    service = QueueService(repo, clock)

    day1 = service.join_queue("q-clinic", "Asha")
    assert day1.token.queue_date == "2026-12-02"
    assert day1.token.display_code == "A-001"

    clock.advance(minutes=10)  # 00:05 IST Dec 3
    day2 = service.join_queue("q-clinic", "Bala")
    assert day2.token.queue_date == "2026-12-03"
    assert day2.token.number == 1
    assert day2.token.display_code == "A-001"
    assert day2.position == 1


@pytest.mark.parametrize("status", [QueueStatus.PAUSED, QueueStatus.CLOSED])
def test_join_queue_rejects_paused_or_closed_queue(status: QueueStatus) -> None:
    clock = FakeClock()
    repo = InMemoryRepository()
    _seed_queue(repo, clock, status=status)
    service = QueueService(repo, clock)

    with pytest.raises(QueueClosedError):
        service.join_queue("q-clinic", "Asha")


def test_join_queue_rejects_when_full() -> None:
    clock = FakeClock()
    repo = InMemoryRepository()
    _seed_queue(repo, clock, max_waiting=2)
    service = QueueService(repo, clock)

    service.join_queue("q-clinic", "Asha")
    service.join_queue("q-clinic", "Bala")
    with pytest.raises(QueueFullError):
        service.join_queue("q-clinic", "Cara")


def test_join_queue_raises_not_found_for_unknown_queue() -> None:
    clock = FakeClock()
    repo = InMemoryRepository()
    service = QueueService(repo, clock)

    with pytest.raises(NotFoundError):
        service.join_queue("q-missing", "Asha")


@pytest.mark.parametrize("bad_name", ["", "   ", "x" * 61])
def test_join_queue_rejects_invalid_name(bad_name: str) -> None:
    clock = FakeClock()
    repo = InMemoryRepository()
    _seed_queue(repo, clock)
    service = QueueService(repo, clock)

    with pytest.raises(ValidationError):
        service.join_queue("q-clinic", bad_name)


@pytest.mark.parametrize("bad_email", ["notanemail", "a@b", "@example.com", "a b@c.com"])
def test_join_queue_rejects_invalid_email(bad_email: str) -> None:
    clock = FakeClock()
    repo = InMemoryRepository()
    _seed_queue(repo, clock)
    service = QueueService(repo, clock)

    with pytest.raises(ValidationError):
        service.join_queue("q-clinic", "Asha", bad_email)
