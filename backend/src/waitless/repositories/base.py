"""Abstract storage contract for queues and tokens."""

from abc import ABC, abstractmethod
from typing import Literal

from waitless.domain.models import Queue, QueueStatus, Token, TokenStatus


class QueueRepository(ABC):
    """Port defining persistence operations needed by WaitLess services."""

    @abstractmethod
    def save_queue(self, queue: Queue) -> None:
        """Create or update a queue record."""

    @abstractmethod
    def get_queue(self, queue_id: str) -> Queue | None:
        """Fetch a queue by id, or None if not found."""

    @abstractmethod
    def list_queues_by_owner(self, owner_id: str) -> list[Queue]:
        """Return all queues owned by the given staff user."""

    @abstractmethod
    def list_queues_by_status(self, status: QueueStatus) -> list[Queue]:
        """Return all queues currently matching the given QueueStatus."""

    @abstractmethod
    def next_token_number(self, queue_id: str, queue_date: str) -> int:
        """Atomically allocate and return the next 1-based token number for a day."""

    @abstractmethod
    def save_token(
        self,
        token: Token,
        expected_status: TokenStatus | None = None,
    ) -> None:
        """Save a token, optionally enforcing expected_status on an existing record."""

    @abstractmethod
    def get_token(self, token_id: str) -> Token | None:
        """Fetch a token by its unguessable token_id, or None if not found."""

    @abstractmethod
    def list_tokens(self, queue_id: str, queue_date: str) -> list[Token]:
        """Return all tokens for a queue on a given YYYY-MM-DD date, ordered by number."""

    @abstractmethod
    def get_idempotent_token_id(self, queue_id: str, idempotency_key: str) -> str | None:
        """Return an existing token_id for an idempotency key, or None."""

    @abstractmethod
    def save_idempotent_token_id(
        self,
        queue_id: str,
        idempotency_key: str,
        token_id: str,
        expires_at_epoch: int,
    ) -> None:
        """Persist an idempotency key -> token_id mapping with expiration epoch."""

    @abstractmethod
    def try_claim_notification(
        self,
        token_id: str,
        kind: Literal["near", "called"],
    ) -> bool:
        """Atomically mark a token notification flag; return False if already claimed."""
