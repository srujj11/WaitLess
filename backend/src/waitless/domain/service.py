"""Core queue application service (pure Python, repository + clock injected)."""

import re
import secrets
from dataclasses import dataclass, replace

from waitless.common.clock import Clock
from waitless.domain.errors import (
    ForbiddenError,
    InvalidTransitionError,
    NotFoundError,
    QueueClosedError,
    QueueFullError,
    ValidationError,
)
from waitless.domain.eta import average_service_minutes, estimate_wait_minutes
from waitless.domain.models import (
    ACTIVE_TOKEN_STATUSES,
    Queue,
    QueueStatus,
    Token,
    TokenStatus,
    display_code,
)
from waitless.domain.queue_day import queue_date_for
from waitless.repositories.base import QueueRepository

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

ALLOWED_TRANSITIONS: dict[TokenStatus, frozenset[TokenStatus]] = {
    TokenStatus.WAITING: frozenset({TokenStatus.CALLED, TokenStatus.CANCELLED}),
    TokenStatus.CALLED: frozenset(
        {TokenStatus.SERVING, TokenStatus.SKIPPED, TokenStatus.CANCELLED}
    ),
    TokenStatus.SERVING: frozenset({TokenStatus.COMPLETED}),
    TokenStatus.SKIPPED: frozenset({TokenStatus.CALLED}),
    TokenStatus.COMPLETED: frozenset(),
    TokenStatus.CANCELLED: frozenset(),
}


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


def _waiting_sort_key(token: Token) -> tuple[bool, int]:
    """Sort priority tokens first, then lowest daily token number."""
    return (not token.is_priority, token.number)


def ordered_waiting_tokens(tokens: list[Token]) -> list[Token]:
    """Return WAITING tokens in the exact order they will be called."""
    waiting = [t for t in tokens if t.status == TokenStatus.WAITING]
    return sorted(waiting, key=_waiting_sort_key)


@dataclass(frozen=True, slots=True)
class JoinResult:
    """Result returned when a visitor joins a queue."""

    token: Token
    position: int
    estimated_wait_minutes: int = 0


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

    def _require_owner(self, queue: Queue, owner_id: str) -> None:
        if queue.owner_id != owner_id:
            raise ForbiddenError("You do not own this queue")

    def _require_token(self, token_id: str) -> Token:
        token = self._repo.get_token(token_id)
        if token is None:
            raise NotFoundError(f"Token {token_id} not found")
        return token

    def _ensure_no_active_token(self, queue_id: str, queue_date: str) -> None:
        tokens = self._repo.list_tokens(queue_id, queue_date)
        active = next((t for t in tokens if t.status in ACTIVE_TOKEN_STATUSES), None)
        if active is not None:
            raise InvalidTransitionError(
                f"Token {active.display_code} is currently {active.status.lower()}; "
                "complete or skip it before calling another"
            )

    def _transition(
        self,
        token: Token,
        target: TokenStatus,
        *,
        called_at_now: bool = False,
        started_at_now: bool = False,
        completed_at_now: bool = False,
    ) -> Token:
        allowed = ALLOWED_TRANSITIONS[token.status]
        if target not in allowed:
            raise InvalidTransitionError(
                f"Cannot move token from {token.status} to {target}"
            )
        now = self._clock.now()
        updated = replace(
            token,
            status=target,
            called_at=now if called_at_now else token.called_at,
            started_at=now if started_at_now else token.started_at,
            completed_at=now if completed_at_now else token.completed_at,
        )
        self._repo.save_token(updated, expected_status=token.status)
        return updated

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
        updated_waiting = ordered_waiting_tokens([*waiting_tokens, token])
        position = next(
            idx + 1
            for idx, item in enumerate(updated_waiting)
            if item.token_id == token.token_id
        )
        avg_minutes = average_service_minutes(queue, today_tokens)
        has_active = any(t.status in ACTIVE_TOKEN_STATUSES for t in today_tokens)
        eta_minutes = estimate_wait_minutes(
            position, avg_minutes, has_active_token=has_active
        )
        return JoinResult(
            token=token,
            position=position,
            estimated_wait_minutes=eta_minutes,
        )

    def get_position(self, token: Token) -> int:
        """Return 1-based waiting position, or 0 when CALLED/SERVING/finished."""
        if token.status != TokenStatus.WAITING:
            return 0
        day_tokens = self._repo.list_tokens(token.queue_id, token.queue_date)
        waiting = ordered_waiting_tokens(day_tokens)
        for idx, item in enumerate(waiting):
            if item.token_id == token.token_id:
                return idx + 1
        return 0

    def call_next(self, queue_id: str, owner_id: str) -> Token | None:
        """Call the next waiting token for today, or return None if none are waiting."""
        queue = self._require_queue(queue_id)
        self._require_owner(queue, owner_id)
        today = queue_date_for(self._clock.now(), queue.timezone)
        self._ensure_no_active_token(queue_id, today)

        waiting = ordered_waiting_tokens(self._repo.list_tokens(queue_id, today))
        if not waiting:
            return None
        next_token = waiting[0]
        return self._transition(next_token, TokenStatus.CALLED, called_at_now=True)

    def start_serving(self, token_id: str, owner_id: str) -> Token:
        """Move a CALLED token to SERVING."""
        token = self._require_token(token_id)
        queue = self._require_queue(token.queue_id)
        self._require_owner(queue, owner_id)
        return self._transition(token, TokenStatus.SERVING, started_at_now=True)

    def complete(self, token_id: str, owner_id: str) -> Token:
        """Move a SERVING token to COMPLETED."""
        token = self._require_token(token_id)
        queue = self._require_queue(token.queue_id)
        self._require_owner(queue, owner_id)
        return self._transition(token, TokenStatus.COMPLETED, completed_at_now=True)

    def skip(self, token_id: str, owner_id: str) -> Token:
        """Mark a CALLED token as SKIPPED (no-show)."""
        token = self._require_token(token_id)
        queue = self._require_queue(token.queue_id)
        self._require_owner(queue, owner_id)
        return self._transition(token, TokenStatus.SKIPPED)

    def recall(self, token_id: str, owner_id: str) -> Token:
        """Call a SKIPPED token again when no other token is active."""
        token = self._require_token(token_id)
        queue = self._require_queue(token.queue_id)
        self._require_owner(queue, owner_id)
        if token.status != TokenStatus.SKIPPED:
            raise InvalidTransitionError(
                f"Only SKIPPED tokens can be recalled (current status: {token.status})"
            )
        today = queue_date_for(self._clock.now(), queue.timezone)
        self._ensure_no_active_token(token.queue_id, today)
        return self._transition(token, TokenStatus.CALLED, called_at_now=True)

    def cancel(self, token_id: str) -> Token:
        """Allow a visitor (or staff) to cancel a WAITING or CALLED token."""
        token = self._require_token(token_id)
        return self._transition(token, TokenStatus.CANCELLED)
