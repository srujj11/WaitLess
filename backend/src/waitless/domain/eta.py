"""Wait-time estimation helpers (pure Python)."""

import math
from statistics import median

from waitless.domain.models import Queue, Token, TokenStatus

ROLLING_SAMPLE_SIZE = 10


def average_service_minutes(queue: Queue, today_completed_tokens: list[Token]) -> float:
    """Estimate typical service time in minutes from the last 10 completed tokens.

    Uses the rolling median instead of a raw mean so a single unusually long visit
    (e.g. 90 minutes) does not distort wait estimates for everyone else.
    Falls back to queue.default_service_minutes when no completed samples exist.
    """
    completed = [
        t
        for t in today_completed_tokens
        if t.status == TokenStatus.COMPLETED
        and t.started_at is not None
        and t.completed_at is not None
        and t.completed_at > t.started_at
    ]
    if not completed:
        return float(queue.default_service_minutes)

    recent = sorted(completed, key=lambda t: t.completed_at)[-ROLLING_SAMPLE_SIZE:]  # type: ignore[arg-type, return-value]
    durations_minutes = [
        (t.completed_at - t.started_at).total_seconds() / 60.0  # type: ignore[operator]
        for t in recent
    ]
    return float(median(durations_minutes))


def estimate_wait_minutes(
    position: int,
    average_minutes: float,
    *,
    has_active_token: bool = False,
) -> int:
    """Return rounded-up estimated wait minutes for a 1-based queue position."""
    if position <= 0 or average_minutes <= 0:
        return 0
    people_ahead = (position - 1) + (1 if has_active_token else 0)
    if people_ahead <= 0:
        return 0
    return int(math.ceil(people_ahead * average_minutes))
