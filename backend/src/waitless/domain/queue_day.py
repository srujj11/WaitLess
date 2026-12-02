"""Helpers for resolving a queue's local calendar day."""

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from waitless.domain.errors import ValidationError


def validate_timezone(timezone_name: str) -> ZoneInfo:
    """Validate an IANA timezone string and return its ZoneInfo."""
    try:
        return ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
        raise ValidationError(f"Invalid timezone: {timezone_name}") from exc


def queue_date_for(now: datetime, timezone_name: str) -> str:
    """Return the local YYYY-MM-DD date string for a UTC/aware instant."""
    if now.tzinfo is None:
        raise ValidationError("Datetime must be timezone-aware")
    tz = validate_timezone(timezone_name)
    return now.astimezone(tz).date().isoformat()
