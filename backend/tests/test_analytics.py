"""Unit tests for pure Python queue analytics calculations."""

from datetime import UTC, datetime, timedelta

from waitless.domain.analytics import (
    compute_duration_stats,
    compute_queue_analytics,
    summarize_day,
)
from waitless.domain.models import Token, TokenStatus


def _tok(
    num: int,
    *,
    queue_date: str = "2026-05-01",
    status: TokenStatus = TokenStatus.COMPLETED,
    created_at: datetime,
    wait_min: float | None = None,
    service_min: float | None = None,
) -> Token:
    called_at = (
        created_at + timedelta(minutes=wait_min) if wait_min is not None else None
    )
    started_at = called_at
    completed_at = (
        started_at + timedelta(minutes=service_min)
        if started_at is not None and service_min is not None
        else None
    )
    return Token(
        token_id=f"tok_{queue_date}_{num}",
        queue_id="q_1",
        queue_date=queue_date,
        number=num,
        display_code=f"A-{num:03d}",
        visitor_name=f"Visitor {num}",
        status=status,
        created_at=created_at,
        called_at=called_at,
        started_at=started_at,
        completed_at=completed_at,
    )


def test_hand_calculated_wait_service_no_show_and_p90() -> None:
    stats = compute_duration_stats([2.0, 4.0, 6.0, 8.0, 10.0])
    # avg = 30/5 = 6.0; median = 6.0; p90 pos = 0.9 * 4 = 3.6 -> 8.0 + 0.6*2.0 = 9.2
    assert stats.count == 5
    assert stats.avg_minutes == 6.0
    assert stats.median_minutes == 6.0
    assert stats.p90_minutes == 9.2

    # Empty day handled safely
    empty = summarize_day("2026-05-01", [])
    assert empty.total == 0
    assert empty.no_show_rate == 0.0
    assert empty.wait_stats.avg_minutes == 0.0
    assert empty.service_stats.p90_minutes == 0.0


def test_single_token_and_missing_timestamps_and_timezone_peak_hours() -> None:
    # 04:00 UTC == 09:30 Asia/Kolkata (hour 9)
    utc_4 = datetime(2026, 5, 1, 4, 0, tzinfo=UTC)
    utc_5 = datetime(2026, 5, 2, 5, 0, tzinfo=UTC)  # 10:30 IST (hour 10)

    day1 = [
        _tok(1, queue_date="2026-05-01", created_at=utc_4, wait_min=5.0, service_min=4.0),
    ]
    day2 = [
        _tok(1, queue_date="2026-05-02", created_at=utc_5, wait_min=10.0, service_min=6.0),
        _tok(
            2,
            queue_date="2026-05-02",
            created_at=utc_5,
            status=TokenStatus.SKIPPED,
            wait_min=15.0,
        ),
        _tok(3, queue_date="2026-05-02", created_at=utc_5, status=TokenStatus.CANCELLED),
        # Waiting token with missing timestamps must not crash or skew averages
        _tok(4, queue_date="2026-05-02", created_at=utc_5, status=TokenStatus.WAITING),
    ]

    result = compute_queue_analytics(
        [("2026-05-01", day1), ("2026-05-02", day2)],
        timezone="Asia/Kolkata",
    )

    assert result.days == 2
    assert result.daily[0].total == 1
    assert result.daily[0].wait_stats.p90_minutes == 5.0
    assert result.daily[1].served == 1
    assert result.daily[1].skipped == 1
    assert result.daily[1].cancelled == 1
    assert result.daily[1].no_show_rate == 25.0  # 1 / 4 * 100

    # Overall: 5 tokens, 2 served, 1 skipped (20.0%), waits=[5,10,15] -> avg/med=10.0, p90=14.0
    assert result.totals.total == 5
    assert result.totals.no_show_rate == 20.0
    assert result.totals.wait_stats.avg_minutes == 10.0
    assert result.totals.wait_stats.median_minutes == 10.0
    assert result.totals.wait_stats.p90_minutes == 14.0
    assert result.totals.service_stats.avg_minutes == 5.0

    # Peak hour is 10 AM IST (4 tokens), while hour 9 AM IST has 1 token
    assert result.hourly[9].count == 1
    assert result.hourly[10].count == 4
    assert result.peak_hours == [10]
