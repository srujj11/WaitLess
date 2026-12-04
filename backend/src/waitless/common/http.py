"""API Gateway HTTP API v2 event parsing and JSON response builders."""

from __future__ import annotations

import base64
import json
import os
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from waitless.common.auth import get_header
from waitless.common.errors import map_error_to_http
from waitless.common.logging import log_event, log_request
from waitless.domain.errors import ValidationError

MAX_BODY_BYTES = 32 * 1024


@dataclass(frozen=True, slots=True)
class HttpRequest:
    """Normalized HTTP request extracted from an API Gateway v2 event."""

    method: str
    path: str
    path_params: dict[str, str]
    query: dict[str, str]
    headers: dict[str, str]
    body: dict[str, Any]
    request_id: str
    raw_event: dict[str, Any]

    def header(self, name: str) -> str | None:
        return get_header(self.headers, name)


def _cors_headers() -> dict[str, str]:
    origin = os.environ.get("CORS_ORIGIN", "http://localhost:5173")
    return {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": origin,
        "Access-Control-Allow-Headers": "Content-Type,Authorization,Idempotency-Key,X-Dev-User",
        "Access-Control-Allow-Methods": "GET,POST,PATCH,OPTIONS",
    }


def json_response(status_code: int, body: Any) -> dict[str, Any]:
    """Build an API Gateway HTTP API v2 JSON response."""
    return {
        "statusCode": status_code,
        "headers": _cors_headers(),
        "body": json.dumps(body, default=str),
    }


def error_response(status_code: int, code: str, message: str) -> dict[str, Any]:
    """Build a consistent WaitLess JSON error response."""
    return json_response(status_code, {"error": {"code": code, "message": message}})


def parse_event(event: dict[str, Any]) -> HttpRequest:
    """Parse an API Gateway HTTP API v2 event into an HttpRequest."""
    http_ctx = event.get("requestContext", {}).get("http", {})
    method = str(http_ctx.get("method") or event.get("httpMethod") or "GET").upper()
    path = str(event.get("rawPath") or http_ctx.get("path") or event.get("path") or "/")
    path_params = {
        str(k): str(v) for k, v in (event.get("pathParameters") or {}).items() if v is not None
    }
    query = {
        str(k): str(v)
        for k, v in (event.get("queryStringParameters") or {}).items()
        if v is not None
    }
    headers = {
        str(k): str(v) for k, v in (event.get("headers") or {}).items() if v is not None
    }
    request_id = str(
        event.get("requestContext", {}).get("requestId") or uuid.uuid4().hex[:12]
    )

    raw_body = event.get("body")
    body: dict[str, Any] = {}
    if raw_body is not None and raw_body != "":
        if event.get("isBase64Encoded"):
            try:
                raw_body = base64.b64decode(raw_body).decode("utf-8")
            except Exception as exc:
                raise ValidationError("Invalid base64 request body") from exc
        if isinstance(raw_body, str):
            if len(raw_body.encode("utf-8")) > MAX_BODY_BYTES:
                raise ValidationError("Request body is too large")
            try:
                parsed = json.loads(raw_body)
            except json.JSONDecodeError as exc:
                raise ValidationError("Request body must be valid JSON") from exc
        elif isinstance(raw_body, dict):
            parsed = raw_body
        else:
            raise ValidationError("Request body must be a JSON object")

        if not isinstance(parsed, dict):
            raise ValidationError("Request body must be a JSON object")
        body = parsed

    return HttpRequest(
        method=method,
        path=path,
        path_params=path_params,
        query=query,
        headers=headers,
        body=body,
        request_id=request_id,
        raw_event=event,
    )


def _extract_queue_id(req: HttpRequest) -> str | None:
    if qid := req.path_params.get("queueId"):
        return qid
    if req.path.startswith("/queues/"):
        parts = req.path.split("/")
        if len(parts) >= 3 and parts[2]:
            return parts[2]
    return None


def handle_http(
    event: dict[str, Any],
    router: Callable[[HttpRequest], dict[str, Any]],
) -> dict[str, Any]:
    """Parse event, handle CORS preflight, invoke router, and log outcome."""
    started = time.perf_counter()
    req_id = str(event.get("requestContext", {}).get("requestId") or "local")
    method = "UNKNOWN"
    path = "/"
    queue_id: str | None = None
    status = 500
    err_code: str | None = None

    try:
        req = parse_event(event)
        req_id = req.request_id
        method = req.method
        path = req.path
        queue_id = _extract_queue_id(req)
        log_event(
            "request_start",
            request_id=req_id,
            route=f"{method} {path}",
            queue_id=queue_id,
        )
        if req.method == "OPTIONS":
            status = 204
            return {"statusCode": 204, "headers": _cors_headers(), "body": ""}
        resp = router(req)
        status = int(resp.get("statusCode", 200))
        return resp
    except Exception as exc:
        status, err_code, message = map_error_to_http(exc)
        return error_response(status, err_code, message)
    finally:
        duration_ms = (time.perf_counter() - started) * 1000.0
        log_request(
            request_id=req_id,
            method=method,
            path=path,
            status=status,
            duration_ms=duration_ms,
            queue_id=queue_id,
            error_code=err_code,
        )
