from datetime import UTC, datetime

import pytest

from waitless.domain.errors import (
    ConflictError,
    ForbiddenError,
    InvalidTransitionError,
    NotFoundError,
    QueueClosedError,
    QueueFullError,
    ValidationError,
    WaitLessError,
)
from waitless.domain.models import Queue, QueueStatus, Token, TokenStatus, display_code


def test_display_code_formats_zero_padded_and_uppercase() -> None:
    assert display_code("A", 7) == "A-007"
    assert display_code("opd", 42) == "OPD-042"
    assert display_code("B", 1005) == "B-1005"


@pytest.mark.parametrize(("prefix", "number"), [("", 1), ("  ", 3), ("A", 0), ("A", -5)])
def test_display_code_rejects_invalid_inputs(prefix: str, number: int) -> None:
    with pytest.raises(ValueError):
        display_code(prefix, number)


def test_queue_and_token_defaults_and_enums() -> None:
    now = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
    queue = Queue(
        queue_id="q-1",
        owner_id="staff-1",
        name="Dr. Rao",
        org_name="City Clinic",
        prefix="A",
        created_at=now,
    )
    token = Token(
        token_id="tok-abc",
        queue_id="q-1",
        queue_date="2026-12-02",
        number=1,
        display_code=display_code("A", 1),
        visitor_name="Asha",
        created_at=now,
    )

    assert queue.status == QueueStatus.OPEN
    assert queue.timezone == "Asia/Kolkata"
    assert queue.default_service_minutes == 5
    assert queue.max_waiting == 100
    assert queue.grace_minutes == 5
    assert token.status == TokenStatus.WAITING
    assert token.is_priority is False
    assert token.called_at is None


def test_domain_errors_inherit_from_waitless_error() -> None:
    for err_cls in (
        ValidationError,
        NotFoundError,
        ForbiddenError,
        QueueClosedError,
        QueueFullError,
        InvalidTransitionError,
        ConflictError,
    ):
        err = err_cls("something failed")
        assert isinstance(err, WaitLessError)
        assert err.message == "something failed"
