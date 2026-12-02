"""Core queue application service (pure Python, repository + clock injected)."""

import re
import secrets
from dataclasses import dataclass

from waitless.common.clock import Clock
from waitless.domain.errors import (
    NotFoundError,
    QueueClosedError,
    QueueFullError,
    ValidationError,
)
from waitless.domain.models import Queue, QueueStatus, Token, TokenStatus, display_code
from waitless.domain.queue_day import queue_date_for
from waitless.repositories.base import QueueRepository

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_visitor_name(visitor_name: str) -> str:
    if not isinstance(visitor_name, str):
        raise ValidationError("Visitor name must be text")
    cleaned = visitor_name.strip()
    if not cleaned or len(cleaned) > 60:
        raise ValidationError("Visitor name must be between 1 and 60 characters")
    return cleaned


def _validate_visitor_email(visitor_email: str | None) -> str | None:
    if visitor_email is None:
        return None
    if not isinstance(visitor_email, str):
        raise ValidationError("Visitor email must be text")
    cleaned = visitor_email.strip()
    if not cleaned:
        return None
    if len(cleaned) > 254 or not _EMAIL_RE.match(cleaned):
        raise ValidationError("Invalid email address")
    return cleaned


@dataclass(frozen=True, slots=True)
class JoinResult:
    """Result returned when a visitor joins a queue."""

    token: Token
    position: int


class QueueService:
    """Coordinates queue rules, token lifecycle transitions, and views."""

    def __init__(self, repo: QueueRepository, clock: Clock) -> None:
        self._repo = repo
        self._clock = clock

    def _require_queue(self, queue_id: str) -> Queue:
        queue = self._repo.get_queue(queue_id)
        if queue is None:
            raise NotFoundError(f"Queue {queue_id} not found")
        return queue

    def join_queue(
        self,
        queue_id: str,
        visitor_name: str,
        visitor_email: str | None = None,
        is_priority: bool = False,
    ) -> JoinResult:
        """Issue a new WAITING token for a visitor in an OPEN queue."""
        clean_name = _validate_visitor_name(visitor_name)
        clean_email = _validate_visitor_email(visitor_email)
        queue = self._require_queue(queue_id)

        if queue.status != QueueStatus.OPEN:
            raise QueueClosedError(f"Queue is currently {queue.status.lower()}")

        now = self._clock.now()
        today = queue_date_for(now, queue.timezone)
        today_tokens = self._repo.list_tokens(queue_id, today)
        waiting_tokens = [t for t in today_tokens if t.status == TokenStatus.WAITING]
        if len(waiting_tokens) >= queue.max_waiting:
            raise QueueFullError("Queue has reached its waiting limit")

        number = self._repo.next_token_number(queue_id, today)
        token = Token(
            token_id=f"tok_{secrets.token_urlsafe(12)}",
            queue_id=queue_id,
            queue_date=today,
            number=number,
            display_code=display_code(queue.prefix, number),
            visitor_name=clean_name,
            visitor_email=clean_email,
            is_priority=bool(is_priority),
            status=TokenStatus.WAITING,
            created_at=now,
        )
        self._repo.save_token(token)
        position = len(waiting_tokens) + 1
        return JoinResult(token=token, position=position)
