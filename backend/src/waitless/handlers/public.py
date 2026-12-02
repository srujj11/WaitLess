"""Lambda handler for public visitor and display-board endpoints."""

from __future__ import annotations

import re
from typing import Any

from waitless.common.http import HttpRequest, handle_http, json_response
from waitless.common.serializers import (
    serialize_queue_status,
    serialize_token_public,
    serialize_token_status,
)
from waitless.common.wiring import get_repository, wire
from waitless.domain.errors import NotFoundError, ValidationError
from waitless.domain.service import QueueService

IDEMPOTENCY_TTL_SECONDS = 24 * 60 * 60

_GET_QUEUE_RE = re.compile(r"^/queues/([^/]+)$")
_JOIN_QUEUE_RE = re.compile(r"^/queues/([^/]+)/tokens$")
_GET_TOKEN_RE = re.compile(r"^/tokens/([^/]+)$")
_CANCEL_TOKEN_RE = re.compile(r"^/tokens/([^/]+)/cancel$")


def _join_payload(
    service: QueueService,
    token_id: str,
) -> dict[str, Any]:
    view = service.get_token_status(token_id)
    return serialize_token_status(view)


def route_public_request(
    req: HttpRequest,
    service: QueueService | None = None,
) -> dict[str, Any]:
    """Dispatch public visitor endpoints."""
    svc = service or wire()

    if req.method == "GET" and (match := _GET_QUEUE_RE.match(req.path)):
        queue_id = req.path_params.get("queueId") or match.group(1)
        return json_response(200, serialize_queue_status(svc.get_queue_status(queue_id)))

    if req.method == "POST" and (match := _JOIN_QUEUE_RE.match(req.path)):
        queue_id = req.path_params.get("queueId") or match.group(1)
        visitor_name = req.body.get("visitorName", req.body.get("name", ""))
        visitor_email = req.body.get("visitorEmail", req.body.get("email"))
        is_priority = req.body.get("isPriority", False)
        if not isinstance(is_priority, bool):
            raise ValidationError("isPriority must be a boolean")

        idem_key = req.header("idempotency-key")
        if idem_key is not None:
            idem_key = idem_key.strip()
            if not idem_key or len(idem_key) > 128:
                raise ValidationError("Idempotency-Key must be 1 to 128 characters")
            repo = svc._repo if service is not None else get_repository()
            existing_token_id = repo.get_idempotent_token_id(queue_id, idem_key)
            if existing_token_id is not None:
                return json_response(200, _join_payload(svc, existing_token_id))

        result = svc.join_queue(
            queue_id,
            visitor_name=visitor_name,
            visitor_email=visitor_email,
            is_priority=is_priority,
        )
        if idem_key is not None:
            repo = svc._repo if service is not None else get_repository()
            expires_at = int(result.token.created_at.timestamp()) + IDEMPOTENCY_TTL_SECONDS
            repo.save_idempotent_token_id(
                queue_id, idem_key, result.token.token_id, expires_at
            )
        return json_response(201, _join_payload(svc, result.token.token_id))

    if req.method == "GET" and (match := _GET_TOKEN_RE.match(req.path)):
        token_id = req.path_params.get("tokenId") or match.group(1)
        return json_response(200, serialize_token_status(svc.get_token_status(token_id)))

    if req.method == "POST" and (match := _CANCEL_TOKEN_RE.match(req.path)):
        token_id = req.path_params.get("tokenId") or match.group(1)
        cancelled = svc.cancel(token_id)
        return json_response(200, serialize_token_public(cancelled))

    raise NotFoundError(f"Route not found: {req.method} {req.path}")


def lambda_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """AWS Lambda entrypoint for public visitor endpoints."""
    del context
    return handle_http(event, route_public_request)
