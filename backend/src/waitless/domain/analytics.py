"""Pure Python analytics calculations for wait time, service time, and peak hours."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from statistics import median
from zoneinfo import ZoneInfo

from waitless.domain.models import Token, TokenStatus


@dataclass(frozen=True, slots=True)
class DurationStats:
    """Summary duration metrics in minutes (0.0 when no valid samples exist)."""

    count: int
    avg_minutes: float
    median_minutes: float
    p90_minutes: float


@dataclass(frozen=True, slots=True)
class DailyAnalytics:
    """Aggregated counts and wait/service durations for one queue day (or total)."""

    queue_date: str
    total: int
    served: int
    skipped: int
    cancelled: int
    no_show_rate: float
    wait_stats: DurationStats
    service_stats: DurationStats


@dataclass(frozen=True, slots=True)
class HourlyBucket:
    """Token creation count for one local hour (0-23)."""

    hour: int
    count: int


@dataclass(frozen=True, slots=True)
class QueueAnalytics:
    """Complete multi-day analytics bundle for a queue."""

    days: int
    timezone: str
    daily: list[DailyAnalytics]
    totals: DailyAnalytics
    hourly: list[HourlyBucket]
    peak_hours: list[int]


def _percentile(sorted_values: list[float], pct: float) -> float:
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    pos = (pct / 100.0) * (len(sorted_values) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    frac = pos - lo
    return sorted_values[lo] * (1.0 - frac) + sorted_values[hi] * frac


def compute_duration_stats(samples_minutes: Sequence[float]) -> DurationStats:
    """Compute count, mean, median, and p90 from positive duration samples."""
    values = sorted(float(v) for v in samples_minutes if v >= 0.0)
    if not values:
        return DurationStats(count=0, avg_minutes=0.0, median_minutes=0.0, p90_minutes=0.0)
    return DurationStats(
        count=len(values),
        avg_minutes=round(sum(values) / len(values), 2),
        median_minutes=round(float(median(values)), 2),
        p90_minutes=round(_percentile(values, 90.0), 2),
    )


def token_wait_minutes(token: Token) -> float | None:
    """Return wait time in minutes (`called_at - created_at`), or None if uncalled."""
    if token.called_at is None or token.called_at < token.created_at:
        return None
    return (token.called_at - token.created_at).total_seconds() / 60.0


def token_service_minutes(token: Token) -> float | None:
    """Return service duration (`completed_at - started_at`), or None if incomplete."""
    if (
        token.started_at is None
        or token.completed_at is None
        or token.completed_at < token.started_at
    ):
        return None
    return (token.completed_at - token.started_at).total_seconds() / 60.0


def summarize_day(queue_date: str, tokens: Sequence[Token]) -> DailyAnalytics:
    """Aggregate outcome counts, no-show rate (%), and wait/service stats for tokens."""
    total = len(tokens)
    served = sum(1 for t in tokens if t.status == TokenStatus.COMPLETED)
    skipped = sum(1 for t in tokens if t.status == TokenStatus.SKIPPED)
    cancelled = sum(1 for t in tokens if t.status == TokenStatus.CANCELLED)
    no_show_rate = round((skipped / total) * 100.0, 1) if total > 0 else 0.0

    waits = [w for t in tokens if (w := token_wait_minutes(t)) is not None]
    services = [s for t in tokens if (s := token_service_minutes(t)) is not None]

    return DailyAnalytics(
        queue_date=queue_date,
        total=total,
        served=served,
        skipped=skipped,
        cancelled=cancelled,
        no_show_rate=no_show_rate,
        wait_stats=compute_duration_stats(waits),
        service_stats=compute_duration_stats(services),
    )


def compute_hourly_distribution(
    tokens: Sequence[Token],
    timezone: str,
) -> tuple[list[HourlyBucket], list[int]]:
    """Bucket token creation timestamps by local hour (0..23) and find peak hours."""
    tz = ZoneInfo(timezone)
    counts = [0] * 24
    for token in tokens:
        local_dt = token.created_at.astimezone(tz)
        counts[local_dt.hour] += 1

    buckets = [HourlyBucket(hour=h, count=counts[h]) for h in range(24)]
    max_count = max(counts) if counts else 0
    peak_hours = [h for h, c in enumerate(counts) if c == max_count] if max_count > 0 else []
    return buckets, peak_hours


def compute_queue_analytics(
    tokens_by_day: Sequence[tuple[str, Sequence[Token]]],
    *,
    timezone: str = "Asia/Kolkata",
) -> QueueAnalytics:
    """Compute per-day breakdown, overall totals, and timezone-aware hourly peaks."""
    daily = [summarize_day(day, day_tokens) for day, day_tokens in tokens_by_day]
    all_tokens = [token for _, day_tokens in tokens_by_day for token in day_tokens]
    totals = summarize_day("TOTAL", all_tokens)
    hourly, peak_hours = compute_hourly_distribution(all_tokens, timezone)
    return QueueAnalytics(
        days=len(tokens_by_day),
        timezone=timezone,
        daily=daily,
        totals=totals,
        hourly=hourly,
        peak_hours=peak_hours,
    )
