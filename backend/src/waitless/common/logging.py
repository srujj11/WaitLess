"""Structured JSON logging for WaitLess Lambda handlers (no PII)."""

import json
import logging

_logger = logging.getLogger("waitless.api")
if not _logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(message)s"))
    _logger.addHandler(_handler)
    _logger.setLevel(logging.INFO)


def log_request(
    *,
    request_id: str,
    method: str,
    path: str,
    status: int,
    duration_ms: float,
    error_code: str | None = None,
) -> None:
    """Emit one JSON log line describing the HTTP request outcome."""
    payload: dict[str, object] = {
        "request_id": request_id,
        "method": method,
        "path": path,
        "status": status,
        "duration_ms": round(duration_ms, 2),
    }
    if error_code is not None:
        payload["error_code"] = error_code
    _logger.info(json.dumps(payload, separators=(",", ":")))
