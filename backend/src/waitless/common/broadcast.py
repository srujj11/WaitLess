"""API Gateway Management API WebSocket broadcaster."""

from __future__ import annotations

import json
import logging
from typing import Any

from waitless.repositories.connections import ConnectionRepository

logger = logging.getLogger(__name__)


def _is_gone_error(exc: Exception) -> bool:
    """Detect API Gateway HTTP 410 GoneException across boto3 and test fakes."""
    if type(exc).__name__ == "GoneException":
        return True
    response = getattr(exc, "response", None)
    if isinstance(response, dict):
        code = response.get("Error", {}).get("Code")
        status = response.get("ResponseMetadata", {}).get("HTTPStatusCode")
        if code == "GoneException" or status == 410:
            return True
    return getattr(exc, "status_code", None) == 410


class WebSocketBroadcaster:
    """Pushes lightweight queue update events to subscribed WebSocket clients."""

    def __init__(
        self,
        *,
        connections: ConnectionRepository,
        endpoint_url: str,
        apigw_client: Any | None = None,
    ) -> None:
        self._connections = connections
        self._endpoint_url = endpoint_url
        self._client = apigw_client

    def _get_client(self) -> Any:
        if self._client is None:
            import boto3

            self._client = boto3.client(
                "apigatewaymanagementapi",
                endpoint_url=self._endpoint_url,
            )
        return self._client

    def broadcast_queue_update(self, queue_id: str, reason: str) -> None:
        """Broadcast `{type, queueId, reason}` with zero personal data.

        Removes stale connections returning GoneException and swallows errors so
        a failed push never fails the main queue operation.
        """
        try:
            targets = self._connections.list_connections_for_queue(queue_id)
        except Exception:
            logger.exception("Failed to list WebSocket connections for queue %s", queue_id)
            return

        if not targets:
            return

        payload = json.dumps(
            {
                "type": "queue_updated",
                "queueId": queue_id,
                "reason": reason,
            }
        ).encode("utf-8")

        client = self._get_client()
        for record in targets:
            try:
                client.post_to_connection(
                    ConnectionId=record.connection_id,
                    Data=payload,
                )
            except Exception as exc:
                if _is_gone_error(exc):
                    try:
                        self._connections.remove_connection(record.connection_id)
                    except Exception:
                        logger.warning(
                            "Failed to clean up stale connection %s",
                            record.connection_id,
                        )
                else:
                    logger.warning(
                        "WebSocket broadcast failed for connection %s: %s",
                        record.connection_id,
                        exc,
                    )
