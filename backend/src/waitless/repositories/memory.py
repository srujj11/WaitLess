"""In-memory repository implementation for local development and unit tests."""

from dataclasses import replace
from threading import Lock
from typing import Literal

from waitless.domain.errors import ConflictError
from waitless.domain.models import Queue, QueueStatus, Token, TokenStatus
from waitless.repositories.base import QueueRepository


class InMemoryRepository(QueueRepository):
    """Thread-safe dictionary-backed implementation of QueueRepository."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._queues: dict[str, Queue] = {}
        self._tokens: dict[str, Token] = {}
        self._counters: dict[tuple[str, str], int] = {}
        self._idempotency: dict[tuple[str, str], str] = {}

    def save_queue(self, queue: Queue) -> None:
        with self._lock:
            self._queues[queue.queue_id] = replace(queue)

    def get_queue(self, queue_id: str) -> Queue | None:
        with self._lock:
            queue = self._queues.get(queue_id)
            return replace(queue) if queue is not None else None

    def list_queues_by_owner(self, owner_id: str) -> list[Queue]:
        with self._lock:
            queues = [
                replace(q)
                for q in self._queues.values()
                if q.owner_id == owner_id
            ]
        return sorted(queues, key=lambda q: (q.created_at, q.queue_id))

    def list_queues_by_status(self, status: QueueStatus) -> list[Queue]:
        with self._lock:
            queues = [
                replace(q)
                for q in self._queues.values()
                if q.status == status
            ]
        return sorted(queues, key=lambda q: (q.created_at, q.queue_id))

    def next_token_number(self, queue_id: str, queue_date: str) -> int:
        key = (queue_id, queue_date)
        with self._lock:
            next_val = self._counters.get(key, 0) + 1
            self._counters[key] = next_val
            return next_val

    def save_token(
        self,
        token: Token,
        expected_status: TokenStatus | None = None,
    ) -> None:
        with self._lock:
            if expected_status is not None:
                existing = self._tokens.get(token.token_id)
                if existing is None or existing.status != expected_status:
                    actual = existing.status if existing is not None else "missing"
                    raise ConflictError(
                        f"Token {token.token_id} expected {expected_status}, got {actual}"
                    )
            self._tokens[token.token_id] = replace(token)

    def get_token(self, token_id: str) -> Token | None:
        with self._lock:
            token = self._tokens.get(token_id)
            return replace(token) if token is not None else None

    def list_tokens(self, queue_id: str, queue_date: str) -> list[Token]:
        with self._lock:
            tokens = [
                replace(t)
                for t in self._tokens.values()
                if t.queue_id == queue_id and t.queue_date == queue_date
            ]
        return sorted(tokens, key=lambda t: t.number)

    def get_idempotent_token_id(self, queue_id: str, idempotency_key: str) -> str | None:
        with self._lock:
            return self._idempotency.get((queue_id, idempotency_key))

    def save_idempotent_token_id(
        self,
        queue_id: str,
        idempotency_key: str,
        token_id: str,
        expires_at_epoch: int,
    ) -> None:
        del expires_at_epoch
        with self._lock:
            self._idempotency.setdefault((queue_id, idempotency_key), token_id)

    def try_claim_notification(
        self,
        token_id: str,
        kind: Literal["near", "called"],
    ) -> bool:
        attr = "notified_near" if kind == "near" else "notified_called"
        with self._lock:
            token = self._tokens.get(token_id)
            if token is None or getattr(token, attr):
                return False
            self._tokens[token_id] = replace(token, **{attr: True})
            return True
