"""Pure Python domain models and constants for WaitLess."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class QueueStatus(StrEnum):
    """Lifecycle status for a queue."""

    OPEN = "OPEN"
    PAUSED = "PAUSED"
    CLOSED = "CLOSED"


class TokenStatus(StrEnum):
    """Lifecycle states for a visitor token."""

    WAITING = "WAITING"
    CALLED = "CALLED"
    SERVING = "SERVING"
    COMPLETED = "COMPLETED"
    SKIPPED = "SKIPPED"
    CANCELLED = "CANCELLED"


TERMINAL_TOKEN_STATUSES = frozenset(
    {TokenStatus.COMPLETED, TokenStatus.CANCELLED}
)
ACTIVE_TOKEN_STATUSES = frozenset(
    {TokenStatus.CALLED, TokenStatus.SERVING}
)


def display_code(prefix: str, number: int) -> str:
    """Format a human-readable token code such as A-007."""
    clean_prefix = prefix.strip().upper()
    if not clean_prefix or number < 1:
        raise ValueError("prefix must be non-empty and number must be >= 1")
    return f"{clean_prefix}-{number:03d}"


@dataclass(slots=True)
class Queue:
    """A single service line or counter."""

    queue_id: str
    owner_id: str
    name: str
    org_name: str
    prefix: str
    created_at: datetime
    status: QueueStatus = QueueStatus.OPEN
    timezone: str = "Asia/Kolkata"
    default_service_minutes: int = 5
    max_waiting: int = 100
    grace_minutes: int = 5


@dataclass(slots=True)
class Token:
    """A digital queue slip issued to a visitor for a given queue day."""

    token_id: str
    queue_id: str
    queue_date: str
    number: int
    display_code: str
    visitor_name: str
    created_at: datetime
    visitor_email: str | None = None
    is_priority: bool = False
    status: TokenStatus = TokenStatus.WAITING
    called_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    notified_near: bool = False
    notified_called: bool = False
