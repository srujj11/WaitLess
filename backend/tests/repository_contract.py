"""Shared contract tests that any QueueRepository implementation must pass."""

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from waitless.domain.errors import ConflictError
from waitless.domain.models import Queue, QueueStatus, Token, TokenStatus, display_code
from waitless.repositories.base import QueueRepository


class RepositoryContractTests:
    """Reusable test mixin for InMemoryRepository and DynamoRepository."""

    def make_repo(self) -> QueueRepository:
        raise NotImplementedError

    def test_save_get_and_list_queues_by_owner(self) -> None:
        repo = self.make_repo()
        now = datetime(2026, 12, 2, 9, 0, tzinfo=UTC)
        q1 = Queue("q-1", "owner-1", "Dr. Rao", "City Clinic", "A", now)
        q2 = Queue("q-2", "owner-2", "Counter 1", "Metro Bank", "B", now)
        q3 = Queue("q-3", "owner-1", "Lab", "City Clinic", "L", now, status=QueueStatus.PAUSED)

        repo.save_queue(q1)
        repo.save_queue(q2)
        repo.save_queue(q3)

        assert repo.get_queue("missing") is None
        loaded = repo.get_queue("q-1")
        assert loaded is not None
        assert loaded.name == "Dr. Rao"

        owner_queues = repo.list_queues_by_owner("owner-1")
        assert {q.queue_id for q in owner_queues} == {"q-1", "q-3"}

    def test_next_token_number_increments_per_queue_and_day(self) -> None:
        repo = self.make_repo()
        assert repo.next_token_number("q-1", "2026-12-02") == 1
        assert repo.next_token_number("q-1", "2026-12-02") == 2
        assert repo.next_token_number("q-1", "2026-12-03") == 1
        assert repo.next_token_number("q-2", "2026-12-02") == 1

    def test_save_get_and_list_tokens_ordered_by_number(self) -> None:
        repo = self.make_repo()
        now = datetime(2026, 12, 2, 9, 0, tzinfo=UTC)
        t2 = Token("tok-2", "q-1", "2026-12-02", 2, display_code("A", 2), "Bala", now)
        t1 = Token("tok-1", "q-1", "2026-12-02", 1, display_code("A", 1), "Asha", now)
        t_other_day = Token("tok-3", "q-1", "2026-12-03", 1, display_code("A", 1), "Cara", now)

        repo.save_token(t2)
        repo.save_token(t1)
        repo.save_token(t_other_day)

        assert repo.get_token("missing") is None
        fetched = repo.get_token("tok-1")
        assert fetched is not None
        assert fetched.visitor_name == "Asha"

        day_tokens = repo.list_tokens("q-1", "2026-12-02")
        assert [t.number for t in day_tokens] == [1, 2]

    def test_conditional_save_token_rejects_stale_expected_status(self) -> None:
        repo = self.make_repo()
        now = datetime(2026, 12, 2, 9, 0, tzinfo=UTC)
        token = Token("tok-1", "q-1", "2026-12-02", 1, display_code("A", 1), "Asha", now)
        repo.save_token(token)

        called = replace(token, status=TokenStatus.CALLED, called_at=now)
        repo.save_token(called, expected_status=TokenStatus.WAITING)

        stale_update = replace(token, status=TokenStatus.CALLED, called_at=now)
        with pytest.raises(ConflictError):
            repo.save_token(stale_update, expected_status=TokenStatus.WAITING)

    def test_idempotency_mapping_stores_first_token_only(self) -> None:
        repo = self.make_repo()
        assert repo.get_idempotent_token_id("q-1", "k-1") is None
        repo.save_idempotent_token_id("q-1", "k-1", "tok-1", 1900000000)
        repo.save_idempotent_token_id("q-1", "k-1", "tok-2", 1900000000)
        assert repo.get_idempotent_token_id("q-1", "k-1") == "tok-1"
