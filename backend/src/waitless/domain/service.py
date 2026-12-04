"""Core queue application service (pure Python, repository + clock injected)."""

import re
import secrets
from dataclasses import dataclass, replace
from datetime import date, timedelta

from waitless.common.clock import Clock
from waitless.domain.analytics import QueueAnalytics, compute_queue_analytics
from waitless.domain.broadcaster import Broadcaster, NoOpBroadcaster
from waitless.domain.errors import (
    ConflictError,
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
from waitless.domain.queue_day import queue_date_for, validate_timezone
from waitless.repositories.base import QueueRepository

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PREFIX_RE = re.compile(r"^[A-Za-z]{1,3}$")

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


def _validate_text(value: str, field_name: str, max_len: int) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be text")
    cleaned = value.strip()
    if not cleaned or len(cleaned) > max_len:
        raise ValidationError(
            f"{field_name} must be between 1 and {max_len} characters"
        )
    return cleaned


def _validate_prefix(prefix: str) -> str:
    if not isinstance(prefix, str):
        raise ValidationError("Prefix must be text")
    cleaned = prefix.strip().upper()
    if not _PREFIX_RE.match(cleaned):
        raise ValidationError("Prefix must be 1 to 3 letters")
    return cleaned


def _validate_positive_int(value: int, field_name: str, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1 or value > maximum:
        raise ValidationError(f"{field_name} must be an integer between 1 and {maximum}")
    return value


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


@dataclass(frozen=True, slots=True)
class QueueStatusView:
    """Public snapshot of a queue (never exposes visitor names or emails)."""

    queue_id: str
    name: str
    org_name: str
    prefix: str
    status: QueueStatus
    now_serving: str | None
    now_serving_status: TokenStatus | None
    next_up: list[str]
    waiting_count: int
    average_service_minutes: float
    estimated_wait_minutes: int


@dataclass(frozen=True, slots=True)
class TokenStatusView:
    """Live visitor-facing status for a single token."""

    token: Token
    queue_name: str
    org_name: str
    queue_status: QueueStatus
    position: int
    estimated_wait_minutes: int
    is_your_turn: bool


@dataclass(frozen=True, slots=True)
class TodaySummaryView:
    """Daily counts and speed metrics shown to queue staff."""

    queue_date: str
    served: int
    waiting: int
    called: int
    serving: int
    skipped: int
    cancelled: int
    total: int
    average_service_minutes: float


class QueueService:
    """Coordinates queue rules, token lifecycle transitions, and views."""

    def __init__(
        self,
        repo: QueueRepository,
        clock: Clock,
        broadcaster: Broadcaster | None = None,
    ) -> None:
        self._repo = repo
        self._clock = clock
        self._broadcaster: Broadcaster = broadcaster or NoOpBroadcaster()

    def _notify_queue_updated(self, queue_id: str, reason: str) -> None:
        try:
            self._broadcaster.broadcast_queue_update(queue_id, reason)
        except Exception:
            # Broadcast failures must never fail core queue mutations.
            return

    def _require_queue(self, queue_id: str) -> Queue:
        queue = self._repo.get_queue(queue_id)
        if queue is None:
            raise NotFoundError(f"Queue {queue_id} not found")
        return queue

    def _require_owner(self, queue: Queue, owner_id: str) -> None:
        if not owner_id or queue.owner_id != owner_id:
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

    def create_queue(
        self,
        owner_id: str,
        name: str,
        org_name: str,
        prefix: str = "A",
        *,
        timezone: str = "Asia/Kolkata",
        default_service_minutes: int = 5,
        max_waiting: int = 100,
        grace_minutes: int = 5,
    ) -> Queue:
        """Create and persist a new queue owned by a staff user."""
        clean_owner = _validate_text(owner_id, "Owner ID", 128)
        clean_name = _validate_text(name, "Queue name", 80)
        clean_org = _validate_text(org_name, "Organisation name", 80)
        clean_prefix = _validate_prefix(prefix)
        validate_timezone(timezone)
        clean_service = _validate_positive_int(
            default_service_minutes, "Default service minutes", 120
        )
        clean_max_waiting = _validate_positive_int(max_waiting, "Max waiting", 500)
        clean_grace = _validate_positive_int(grace_minutes, "Grace minutes", 60)

        queue = Queue(
            queue_id=f"q_{secrets.token_urlsafe(6)}",
            owner_id=clean_owner,
            name=clean_name,
            org_name=clean_org,
            prefix=clean_prefix,
            status=QueueStatus.OPEN,
            timezone=timezone,
            default_service_minutes=clean_service,
            max_waiting=clean_max_waiting,
            grace_minutes=clean_grace,
            created_at=self._clock.now(),
        )
        self._repo.save_queue(queue)
        return queue

    def list_my_queues(self, owner_id: str) -> list[Queue]:
        """Return all queues owned by the given staff user."""
        clean_owner = _validate_text(owner_id, "Owner ID", 128)
        return self._repo.list_queues_by_owner(clean_owner)

    def set_queue_status(
        self,
        queue_id: str,
        owner_id: str,
        status: QueueStatus,
    ) -> Queue:
        """Open, pause, or close a queue after verifying ownership."""
        queue = self._require_queue(queue_id)
        self._require_owner(queue, owner_id)
        if not isinstance(status, QueueStatus):
            raise ValidationError(f"Invalid queue status: {status}")
        updated = replace(queue, status=status)
        self._repo.save_queue(updated)
        self._notify_queue_updated(queue_id, "queue_status_changed")
        return updated

    def update_queue(
        self,
        queue_id: str,
        owner_id: str,
        *,
        name: str | None = None,
        org_name: str | None = None,
        prefix: str | None = None,
        timezone: str | None = None,
        default_service_minutes: int | None = None,
        max_waiting: int | None = None,
        grace_minutes: int | None = None,
        status: QueueStatus | None = None,
    ) -> Queue:
        """Update queue settings after verifying ownership."""
        queue = self._require_queue(queue_id)
        self._require_owner(queue, owner_id)
        if timezone is not None:
            validate_timezone(timezone)
        if status is not None and not isinstance(status, QueueStatus):
            raise ValidationError(f"Invalid queue status: {status}")

        updated = replace(
            queue,
            name=_validate_text(name, "Queue name", 80) if name is not None else queue.name,
            org_name=(
                _validate_text(org_name, "Organisation name", 80)
                if org_name is not None
                else queue.org_name
            ),
            prefix=_validate_prefix(prefix) if prefix is not None else queue.prefix,
            timezone=timezone if timezone is not None else queue.timezone,
            default_service_minutes=(
                _validate_positive_int(
                    default_service_minutes, "Default service minutes", 120
                )
                if default_service_minutes is not None
                else queue.default_service_minutes
            ),
            max_waiting=(
                _validate_positive_int(max_waiting, "Max waiting", 500)
                if max_waiting is not None
                else queue.max_waiting
            ),
            grace_minutes=(
                _validate_positive_int(grace_minutes, "Grace minutes", 60)
                if grace_minutes is not None
                else queue.grace_minutes
            ),
            status=status if status is not None else queue.status,
        )
        self._repo.save_queue(updated)
        self._notify_queue_updated(queue_id, "queue_updated")
        return updated

    def join_queue(
        self,
        queue_id: str,
        visitor_name: str,
        visitor_email: str | None = None,
        is_priority: bool = False,
    ) -> JoinResult:
        """Issue a new WAITING token for a visitor in an OPEN queue."""
        clean_name = _validate_text(visitor_name, "Visitor name", 60)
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
        self._notify_queue_updated(queue_id, "token_joined")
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

    def get_queue_status(self, queue_id: str) -> QueueStatusView:
        """Return public queue info for the join page and TV display board."""
        queue = self._require_queue(queue_id)
        today = queue_date_for(self._clock.now(), queue.timezone)
        day_tokens = self._repo.list_tokens(queue_id, today)
        active = next((t for t in day_tokens if t.status in ACTIVE_TOKEN_STATUSES), None)
        waiting = ordered_waiting_tokens(day_tokens)
        avg_minutes = average_service_minutes(queue, day_tokens)
        # Estimated wait for a new visitor joining right now
        eta_for_new = estimate_wait_minutes(
            len(waiting) + 1, avg_minutes, has_active_token=active is not None
        )
        return QueueStatusView(
            queue_id=queue.queue_id,
            name=queue.name,
            org_name=queue.org_name,
            prefix=queue.prefix,
            status=queue.status,
            now_serving=active.display_code if active is not None else None,
            now_serving_status=active.status if active is not None else None,
            next_up=[t.display_code for t in waiting[:3]],
            waiting_count=len(waiting),
            average_service_minutes=avg_minutes,
            estimated_wait_minutes=eta_for_new,
        )

    def get_token_status(self, token_id: str) -> TokenStatusView:
        """Return live status, position, ETA, and turn flag for a visitor token."""
        token = self._require_token(token_id)
        queue = self._require_queue(token.queue_id)
        day_tokens = self._repo.list_tokens(token.queue_id, token.queue_date)
        waiting = ordered_waiting_tokens(day_tokens)
        active = next((t for t in day_tokens if t.status in ACTIVE_TOKEN_STATUSES), None)

        position = 0
        if token.status == TokenStatus.WAITING:
            for idx, item in enumerate(waiting):
                if item.token_id == token.token_id:
                    position = idx + 1
                    break

        avg_minutes = average_service_minutes(queue, day_tokens)
        eta_minutes = estimate_wait_minutes(
            position, avg_minutes, has_active_token=active is not None
        )
        return TokenStatusView(
            token=token,
            queue_name=queue.name,
            org_name=queue.org_name,
            queue_status=queue.status,
            position=position,
            estimated_wait_minutes=eta_minutes,
            is_your_turn=token.status == TokenStatus.CALLED,
        )

    def list_today_tokens(self, queue_id: str, owner_id: str) -> list[Token]:
        """Return all tokens for today's queue day for the queue owner."""
        queue = self._require_queue(queue_id)
        self._require_owner(queue, owner_id)
        today = queue_date_for(self._clock.now(), queue.timezone)
        return self._repo.list_tokens(queue_id, today)

    def get_today_summary(self, queue_id: str, owner_id: str) -> TodaySummaryView:
        """Return today's counts by status and rolling service time for staff."""
        queue = self._require_queue(queue_id)
        self._require_owner(queue, owner_id)
        today = queue_date_for(self._clock.now(), queue.timezone)
        day_tokens = self._repo.list_tokens(queue_id, today)
        counts = {status: 0 for status in TokenStatus}
        for token in day_tokens:
            counts[token.status] += 1
        return TodaySummaryView(
            queue_date=today,
            served=counts[TokenStatus.COMPLETED],
            waiting=counts[TokenStatus.WAITING],
            called=counts[TokenStatus.CALLED],
            serving=counts[TokenStatus.SERVING],
            skipped=counts[TokenStatus.SKIPPED],
            cancelled=counts[TokenStatus.CANCELLED],
            total=len(day_tokens),
            average_service_minutes=average_service_minutes(queue, day_tokens),
        )

    def get_queue_analytics(
        self,
        queue_id: str,
        owner_id: str,
        *,
        days: int = 7,
    ) -> tuple[QueueAnalytics, list[Token]]:
        """Aggregate up to 14 days of analytics using one query per queue-day partition."""
        if isinstance(days, bool) or not isinstance(days, int) or days < 1 or days > 14:
            raise ValidationError("days must be an integer between 1 and 14")
        queue = self._require_queue(queue_id)
        self._require_owner(queue, owner_id)
        end_date = date.fromisoformat(queue_date_for(self._clock.now(), queue.timezone))
        tokens_by_day: list[tuple[str, list[Token]]] = []
        all_tokens: list[Token] = []
        for offset in range(days - 1, -1, -1):
            day_str = (end_date - timedelta(days=offset)).isoformat()
            day_tokens = self._repo.list_tokens(queue_id, day_str)
            tokens_by_day.append((day_str, day_tokens))
            all_tokens.extend(day_tokens)
        analytics = compute_queue_analytics(tokens_by_day, timezone=queue.timezone)
        return analytics, all_tokens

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
        updated = self._transition(next_token, TokenStatus.CALLED, called_at_now=True)
        self._notify_queue_updated(queue_id, "token_called")
        return updated

    def start_serving(self, token_id: str, owner_id: str) -> Token:
        """Move a CALLED token to SERVING."""
        token = self._require_token(token_id)
        queue = self._require_queue(token.queue_id)
        self._require_owner(queue, owner_id)
        updated = self._transition(token, TokenStatus.SERVING, started_at_now=True)
        self._notify_queue_updated(token.queue_id, "token_serving")
        return updated

    def complete(self, token_id: str, owner_id: str) -> Token:
        """Move a SERVING token to COMPLETED."""
        token = self._require_token(token_id)
        queue = self._require_queue(token.queue_id)
        self._require_owner(queue, owner_id)
        updated = self._transition(token, TokenStatus.COMPLETED, completed_at_now=True)
        self._notify_queue_updated(token.queue_id, "token_completed")
        return updated

    def skip(self, token_id: str, owner_id: str) -> Token:
        """Mark a CALLED token as SKIPPED (no-show)."""
        token = self._require_token(token_id)
        queue = self._require_queue(token.queue_id)
        self._require_owner(queue, owner_id)
        updated = self._transition(token, TokenStatus.SKIPPED)
        self._notify_queue_updated(token.queue_id, "token_skipped")
        return updated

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
        updated = self._transition(token, TokenStatus.CALLED, called_at_now=True)
        self._notify_queue_updated(token.queue_id, "token_recalled")
        return updated

    def cancel(self, token_id: str) -> Token:
        """Allow a visitor (or staff) to cancel a WAITING or CALLED token."""
        token = self._require_token(token_id)
        updated = self._transition(token, TokenStatus.CANCELLED)
        self._notify_queue_updated(token.queue_id, "token_cancelled")
        return updated

    def sweep_expired_called_tokens(self) -> list[Token]:
        """Auto-skip CALLED tokens on OPEN queues past grace_minutes (idempotent)."""
        now = self._clock.now()
        skipped: list[Token] = []
        for queue in self._repo.list_queues_by_status(QueueStatus.OPEN):
            today = queue_date_for(now, queue.timezone)
            grace = timedelta(minutes=queue.grace_minutes)
            for token in self._repo.list_tokens(queue.queue_id, today):
                if token.status != TokenStatus.CALLED or token.called_at is None:
                    continue
                if (now - token.called_at) <= grace:
                    continue
                try:
                    updated = self._transition(token, TokenStatus.SKIPPED)
                except ConflictError:
                    # Staff or a concurrent sweeper run already transitioned this token.
                    continue
                self._notify_queue_updated(queue.queue_id, "token_auto_skipped")
                skipped.append(updated)
        return skipped
