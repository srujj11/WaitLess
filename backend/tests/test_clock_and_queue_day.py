from datetime import UTC, datetime

import pytest

from waitless.common.clock import Clock, FakeClock
from waitless.domain.errors import ValidationError
from waitless.domain.queue_day import queue_date_for


def test_real_clock_returns_utc_aware_datetime() -> None:
    now = Clock().now()
    assert now.tzinfo is UTC


def test_fake_clock_set_and_advance() -> None:
    clock = FakeClock(datetime(2026, 12, 2, 10, 0, tzinfo=UTC))
    assert clock.now() == datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
    clock.advance(minutes=15)
    assert clock.now() == datetime(2026, 12, 2, 10, 15, tzinfo=UTC)
    clock.set(datetime(2026, 12, 3, 0, 0, tzinfo=UTC))
    assert clock.now() == datetime(2026, 12, 3, 0, 0, tzinfo=UTC)


def test_queue_date_flips_at_ist_midnight_not_utc_midnight() -> None:
    # IST is UTC+05:30, so 18:29 UTC is 23:59 IST (same date)
    before_ist_midnight = datetime(2026, 12, 2, 18, 29, tzinfo=UTC)
    assert queue_date_for(before_ist_midnight, "Asia/Kolkata") == "2026-12-02"

    # 18:30 UTC is 00:00 IST (next date in India even though UTC is still Dec 2)
    at_ist_midnight = datetime(2026, 12, 2, 18, 30, tzinfo=UTC)
    assert queue_date_for(at_ist_midnight, "Asia/Kolkata") == "2026-12-03"

    # 18:31 UTC is 00:01 IST (next date in India)
    after_ist_midnight = datetime(2026, 12, 2, 18, 31, tzinfo=UTC)
    assert queue_date_for(after_ist_midnight, "Asia/Kolkata") == "2026-12-03"


def test_queue_date_rejects_invalid_timezone() -> None:
    now = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
    with pytest.raises(ValidationError):
        queue_date_for(now, "Mars/Olympus")
