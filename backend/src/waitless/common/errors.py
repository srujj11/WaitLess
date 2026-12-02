"""HTTP error mapping for Lambda API handlers."""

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


class UnauthorizedError(WaitLessError):
    """Raised when a request lacks valid authentication."""

    code = "UNAUTHORIZED"


_STATUS_BY_ERROR: dict[type[WaitLessError], int] = {
    ValidationError: 400,
    UnauthorizedError: 401,
    ForbiddenError: 403,
    NotFoundError: 404,
    ConflictError: 409,
    InvalidTransitionError: 409,
    QueueClosedError: 409,
    QueueFullError: 429,
}


def map_error_to_http(exc: Exception) -> tuple[int, str, str]:
    """Map an exception to (http_status, error_code, public_message)."""
    if isinstance(exc, WaitLessError):
        status = _STATUS_BY_ERROR.get(type(exc), 400)
        return status, exc.code, exc.message
    return 500, "INTERNAL_ERROR", "Internal server error"
