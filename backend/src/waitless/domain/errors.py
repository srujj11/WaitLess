"""Domain error types for WaitLess (independent of HTTP/AWS)."""


class WaitLessError(Exception):
    """Base error for all WaitLess domain and repository failures."""

    code = "DOMAIN_ERROR"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ValidationError(WaitLessError):
    """Raised when caller input fails domain validation."""

    code = "VALIDATION_ERROR"


class NotFoundError(WaitLessError):
    """Raised when a queue or token does not exist."""

    code = "NOT_FOUND"


class ForbiddenError(WaitLessError):
    """Raised when a user tries to access or mutate another owner's queue."""

    code = "FORBIDDEN"


class QueueClosedError(WaitLessError):
    """Raised when joining a queue that is paused or closed."""

    code = "QUEUE_CLOSED"


class QueueFullError(WaitLessError):
    """Raised when waiting tokens reach the queue's max_waiting limit."""

    code = "QUEUE_FULL"


class InvalidTransitionError(WaitLessError):
    """Raised when an action is invalid for the token's current state."""

    code = "INVALID_TRANSITION"


class ConflictError(WaitLessError):
    """Raised on concurrent state conflicts (e.g. conditional write failure)."""

    code = "CONFLICT"
