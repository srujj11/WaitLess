"""Structured JSON logging for WaitLess Lambda handlers (strictly zero PII)."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

_logger = logging.getLogger("waitless.api")
if not _logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(message)s"))
    _logger.addHandler(_handler)
    _logger.setLevel(logging.INFO)

_FORBIDDEN_PII_KEYS = frozenset(
    {
        "visitorName",
        "visitor_name",
        "visitorEmail",
        "visitor_email",
        "email",
        "authorization",
        "Authorization",
    }
)


def _strip_pii(data: dict[str, Any] | None) -> dict[str, Any]:
    if not data:
        return {}
    return {k: v for k, v in data.items() if k not in _FORBIDDEN_PII_KEYS}


def log_event(
    event_type: str,
    *,
    request_id: str,
    route: str,
    status: int | None = None,
    duration_ms: float | None = None,
    queue_id: str | None = None,
    error_code: str | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
    """Emit one JSON log line with request context and strictly zero visitor PII."""
    payload: dict[str, Any] = {
        "event": event_type,
        "request_id": request_id,
        "route": route,
    }
    if status is not None:
        payload["status"] = status
    if duration_ms is not None:
        payload["duration_ms"] = round(duration_ms, 2)
    if queue_id:
        payload["queue_id"] = queue_id
    if error_code is not None:
        payload["error_code"] = error_code
    payload.update(_strip_pii(extra))
    _logger.info(json.dumps(payload, separators=(",", ":"), default=str))


def log_request(
    *,
    request_id: str,
    method: str,
    path: str,
    status: int,
    duration_ms: float,
    queue_id: str | None = None,
    error_code: str | None = None,
) -> None:
    """Emit one JSON log line describing the HTTP request outcome."""
    log_event(
        "request_end",
        request_id=request_id,
        route=f"{method} {path}",
        status=status,
        duration_ms=duration_ms,
        queue_id=queue_id,
        error_code=error_code,
        extra={"method": method, "path": path},
    )


@contextmanager
def trace_lambda(
    *,
    route: str,
    context: Any = None,
    queue_id: str | None = None,
) -> Iterator[dict[str, Any]]:
    """Log JSON start, end, and error events for non-HTTP Lambdas."""
    request_id = str(getattr(context, "aws_request_id", None) or "local")
    started = time.perf_counter()
    state: dict[str, Any] = {"status": 200, "queue_id": queue_id, "error_code": None}
    log_event("lambda_start", request_id=request_id, route=route, queue_id=queue_id)
    try:
        yield state
    except Exception as exc:
        state["status"] = 500
        state["error_code"] = type(exc).__name__
        raise
    finally:
        duration_ms = (time.perf_counter() - started) * 1000.0
        log_event(
            "lambda_end",
            request_id=request_id,
            route=route,
            status=int(state.get("status", 200)),
            duration_ms=duration_ms,
            queue_id=state.get("queue_id"),
            error_code=state.get("error_code"),
        )
