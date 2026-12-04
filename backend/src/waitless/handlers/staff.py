"""Lambda handler for authenticated staff queue management and token actions."""

from __future__ import annotations

import os
import re
import time
from typing import Any

from waitless.common.auth import get_current_user
from waitless.common.http import HttpRequest, handle_http, json_response
from waitless.common.serializers import (
    serialize_analytics,
    serialize_queue,
    serialize_today_summary,
    serialize_token_staff,
)
from waitless.common.wiring import wire
from waitless.domain.errors import NotFoundError, ValidationError
from waitless.domain.models import QueueStatus
from waitless.domain.service import QueueService, ordered_waiting_tokens

_PATCH_QUEUE_RE = re.compile(r"^/queues/([^/]+)$")
_QUEUE_TOKENS_RE = re.compile(r"^/queues/([^/]+)/tokens$")
_QUEUE_SUMMARY_RE = re.compile(r"^/queues/([^/]+)/summary$")
_QUEUE_ANALYTICS_RE = re.compile(r"^/queues/([^/]+)/analytics$")
_CALL_NEXT_RE = re.compile(r"^/queues/([^/]+)/call-next$")
_TOKEN_ACTION_RE = re.compile(r"^/tokens/([^/]+)/(start|complete|skip|recall)$")

ANALYTICS_CACHE_TTL_SECONDS = 30.0
_ANALYTICS_CACHE: dict[tuple[str, str, int], tuple[float, dict[str, Any]]] = {}


def _parse_queue_status(raw: Any) -> QueueStatus:
    if not isinstance(raw, str):
        raise ValidationError("Queue status must be OPEN, PAUSED, or CLOSED")
    try:
        return QueueStatus(raw.strip().upper())
    except ValueError as exc:
        raise ValidationError("Queue status must be OPEN, PAUSED, or CLOSED") from exc


def route_staff_request(
    req: HttpRequest,
    service: QueueService | None = None,
) -> dict[str, Any]:
    """Dispatch authenticated staff endpoints."""
    owner_id = get_current_user(req.raw_event)
    svc = service or wire()

    if req.method == "POST" and req.path == "/queues":
        queue = svc.create_queue(
            owner_id=owner_id,
            name=req.body.get("name", ""),
            org_name=req.body.get("orgName", ""),
            prefix=req.body.get("prefix", "A"),
            timezone=req.body.get("timezone", "Asia/Kolkata"),
            default_service_minutes=req.body.get("defaultServiceMinutes", 5),
            max_waiting=req.body.get("maxWaiting", 100),
            grace_minutes=req.body.get("graceMinutes", 5),
        )
        return json_response(201, serialize_queue(queue))

    if req.method == "GET" and req.path == "/my/queues":
        queues = svc.list_my_queues(owner_id)
        return json_response(200, {"queues": [serialize_queue(q) for q in queues]})

    if req.method == "PATCH" and (match := _PATCH_QUEUE_RE.match(req.path)):
        queue_id = req.path_params.get("queueId") or match.group(1)
        status = (
            _parse_queue_status(req.body["status"]) if "status" in req.body else None
        )
        updated = svc.update_queue(
            queue_id,
            owner_id,
            name=req.body.get("name"),
            org_name=req.body.get("orgName"),
            prefix=req.body.get("prefix"),
            timezone=req.body.get("timezone"),
            default_service_minutes=req.body.get("defaultServiceMinutes"),
            max_waiting=req.body.get("maxWaiting"),
            grace_minutes=req.body.get("graceMinutes"),
            status=status,
        )
        return json_response(200, serialize_queue(updated))

    if req.method == "GET" and (match := _QUEUE_TOKENS_RE.match(req.path)):
        queue_id = req.path_params.get("queueId") or match.group(1)
        all_tokens = svc.list_today_tokens(queue_id, owner_id)
        waiting = ordered_waiting_tokens(all_tokens)
        return json_response(
            200,
            {
                "tokens": [serialize_token_staff(t) for t in all_tokens],
                "waitingOrder": [t.token_id for t in waiting],
            },
        )

    if req.method == "GET" and (match := _QUEUE_SUMMARY_RE.match(req.path)):
        queue_id = req.path_params.get("queueId") or match.group(1)
        summary = svc.get_today_summary(queue_id, owner_id)
        return json_response(200, serialize_today_summary(summary))

    if req.method == "GET" and (match := _QUEUE_ANALYTICS_RE.match(req.path)):
        queue_id = req.path_params.get("queueId") or match.group(1)
        raw_days = req.query.get("days", "7")
        try:
            days = int(raw_days)
        except ValueError as exc:
            raise ValidationError("days must be an integer between 1 and 14") from exc
        use_cache = os.environ.get("STORAGE_BACKEND", "memory").strip().lower() == "dynamodb"
        cache_key = (owner_id, queue_id, days)
        now_mono = time.monotonic()
        if use_cache and (cached := _ANALYTICS_CACHE.get(cache_key)):
            expires_at, cached_payload = cached
            if now_mono < expires_at:
                return json_response(200, cached_payload)
        analytics, tokens = svc.get_queue_analytics(queue_id, owner_id, days=days)
        payload = serialize_analytics(analytics, tokens)
        if use_cache:
            _ANALYTICS_CACHE[cache_key] = (
                now_mono + ANALYTICS_CACHE_TTL_SECONDS,
                payload,
            )
        return json_response(200, payload)

    if req.method == "POST" and (match := _CALL_NEXT_RE.match(req.path)):
        queue_id = req.path_params.get("queueId") or match.group(1)
        called = svc.call_next(queue_id, owner_id)
        return json_response(
            200,
            {"token": serialize_token_staff(called) if called is not None else None},
        )

    if req.method == "POST" and (match := _TOKEN_ACTION_RE.match(req.path)):
        token_id = req.path_params.get("tokenId") or match.group(1)
        action = match.group(2)
        actions = {
            "start": svc.start_serving,
            "complete": svc.complete,
            "skip": svc.skip,
            "recall": svc.recall,
        }
        updated_token = actions[action](token_id, owner_id)
        return json_response(200, serialize_token_staff(updated_token))

    raise NotFoundError(f"Route not found: {req.method} {req.path}")


def lambda_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """AWS Lambda entrypoint for staff endpoints."""
    del context
    return handle_http(event, route_staff_request)
