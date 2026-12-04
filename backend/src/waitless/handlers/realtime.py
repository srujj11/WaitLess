"""Lambda handler for API Gateway WebSocket routes."""

from __future__ import annotations

import json
from typing import Any

from waitless.common.clock import Clock
from waitless.common.logging import trace_lambda
from waitless.common.wiring import get_connection_repository, get_repository
from waitless.repositories.base import QueueRepository
from waitless.repositories.connections import CONNECTION_TTL_SECONDS, ConnectionRepository

MAX_WS_BODY_BYTES = 4096


def _ws_response(status_code: int, body: dict[str, Any]) -> dict[str, Any]:
    return {"statusCode": status_code, "body": json.dumps(body)}


def _ws_error(status_code: int, code: str, message: str) -> dict[str, Any]:
    return _ws_response(status_code, {"error": {"code": code, "message": message}})


def _parse_ws_body(raw_body: Any) -> dict[str, Any] | None:
    if not isinstance(raw_body, str) or not raw_body.strip():
        return None
    if len(raw_body.encode("utf-8")) > MAX_WS_BODY_BYTES:
        return None
    try:
        parsed = json.loads(raw_body)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def handle_websocket_event(
    event: dict[str, Any],
    *,
    queue_repo: QueueRepository | None = None,
    conn_repo: ConnectionRepository | None = None,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """Process $connect, $disconnect, subscribe, ping, and $default WebSocket events."""
    ctx = event.get("requestContext") or {}
    route_key = str(ctx.get("routeKey") or "$default")
    connection_id = ctx.get("connectionId")
    if not isinstance(connection_id, str) or not connection_id.strip():
        return _ws_error(400, "VALIDATION_ERROR", "Missing connectionId")

    q_repo = queue_repo or get_repository()
    c_repo = conn_repo or get_connection_repository()
    clk = clock or Clock()

    if route_key == "$connect":
        return _ws_response(200, {"status": "connected"})

    if route_key == "$disconnect":
        c_repo.remove_connection(connection_id)
        return _ws_response(200, {"status": "disconnected"})

    if route_key == "ping":
        return _ws_response(200, {"type": "pong"})

    if route_key == "subscribe":
        payload = _parse_ws_body(event.get("body"))
        if payload is None:
            return _ws_error(400, "VALIDATION_ERROR", "Invalid WebSocket JSON payload")

        queue_id = payload.get("queueId")
        if not isinstance(queue_id, str) or not queue_id.strip():
            return _ws_error(400, "VALIDATION_ERROR", "queueId is required")
        queue_id = queue_id.strip()

        token_id = payload.get("tokenId")
        if token_id is not None and not isinstance(token_id, str):
            return _ws_error(400, "VALIDATION_ERROR", "tokenId must be a string")

        if q_repo.get_queue(queue_id) is None:
            return _ws_error(404, "NOT_FOUND", f"Queue {queue_id} not found")

        ttl = int(clk.now().timestamp()) + CONNECTION_TTL_SECONDS
        c_repo.add_connection(connection_id, queue_id, token_id=token_id, ttl=ttl)
        return _ws_response(200, {"type": "subscribed", "queueId": queue_id})

    return _ws_error(400, "UNKNOWN_ACTION", f"Unsupported WebSocket route: {route_key}")


def lambda_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """AWS Lambda entrypoint for API Gateway WebSocket events."""
    ctx = event.get("requestContext") or {}
    route_key = str(ctx.get("routeKey") or "$default")
    with trace_lambda(route=f"ws:{route_key}", context=context) as state:
        resp = handle_websocket_event(event)
        state["status"] = int(resp.get("statusCode", 200))
        return resp
