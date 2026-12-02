"""Injectable time providers so business logic never calls datetime.now() directly."""

from datetime import UTC, datetime, timedelta


class Clock:
    """Real system clock returning timezone-aware UTC datetimes."""

    def now(self) -> datetime:
        """Return the current UTC datetime."""
        return datetime.now(UTC)


class FakeClock(Clock):
    """Deterministic clock for unit tests."""

    def __init__(self, initial: datetime | None = None) -> None:
        base = initial or datetime(2026, 12, 2, 4, 30, tzinfo=UTC)
        if base.tzinfo is None:
            raise ValueError("FakeClock initial datetime must be timezone-aware")
        self._now = base.astimezone(UTC)

    def now(self) -> datetime:
        return self._now

    def set(self, dt: datetime) -> None:
        """Jump the fake clock to an exact timezone-aware instant."""
        if dt.tzinfo is None:
            raise ValueError("FakeClock datetime must be timezone-aware")
        self._now = dt.astimezone(UTC)

    def advance(self, *, seconds: int = 0, minutes: int = 0, hours: int = 0, days: int = 0) -> None:
        """Move the fake clock forward by the given duration."""
        self._now += timedelta(seconds=seconds, minutes=minutes, hours=hours, days=days)
