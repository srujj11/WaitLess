"""Connection storage for WebSocket subscribers."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from threading import Lock
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key

CONNECTION_TTL_SECONDS = 2 * 60 * 60


@dataclass(frozen=True, slots=True)
class ConnectionRecord:
    """Represents one subscribed WebSocket client."""

    connection_id: str
    queue_id: str
    token_id: str | None = None
    ttl: int = 0


class ConnectionRepository(ABC):
    """Port for storing active WebSocket connections by queueId."""

    @abstractmethod
    def add_connection(
        self,
        connection_id: str,
        queue_id: str,
        *,
        token_id: str | None = None,
        ttl: int,
    ) -> None:
        """Register or update a WebSocket subscription."""

    @abstractmethod
    def remove_connection(self, connection_id: str) -> None:
        """Delete a WebSocket connection record."""

    @abstractmethod
    def list_connections_for_queue(self, queue_id: str) -> list[ConnectionRecord]:
        """List all subscribed connections for a queue."""


class InMemoryConnectionRepository(ConnectionRepository):
    """In-memory connection store for unit tests and local dev."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._connections: dict[str, ConnectionRecord] = {}

    def add_connection(
        self,
        connection_id: str,
        queue_id: str,
        *,
        token_id: str | None = None,
        ttl: int,
    ) -> None:
        with self._lock:
            self._connections[connection_id] = ConnectionRecord(
                connection_id=connection_id,
                queue_id=queue_id,
                token_id=token_id,
                ttl=ttl,
            )

    def remove_connection(self, connection_id: str) -> None:
        with self._lock:
            self._connections.pop(connection_id, None)

    def list_connections_for_queue(self, queue_id: str) -> list[ConnectionRecord]:
        with self._lock:
            return [
                rec
                for rec in self._connections.values()
                if rec.queue_id == queue_id
            ]


class DynamoConnectionRepository(ConnectionRepository):
    """DynamoDB-backed connection store using waitless-connections."""

    def __init__(
        self,
        *,
        table_name: str | None = None,
        dynamodb_resource: Any = None,
    ) -> None:
        resource = dynamodb_resource or boto3.resource("dynamodb")
        self._table = resource.Table(
            table_name
            or os.environ.get("WAITLESS_CONNECTIONS_TABLE", "waitless-connections")
        )

    def add_connection(
        self,
        connection_id: str,
        queue_id: str,
        *,
        token_id: str | None = None,
        ttl: int,
    ) -> None:
        item: dict[str, Any] = {
            "connectionId": connection_id,
            "queueId": queue_id,
            "ttl": int(ttl),
        }
        if token_id is not None:
            item["tokenId"] = token_id
        self._table.put_item(Item=item)

    def remove_connection(self, connection_id: str) -> None:
        self._table.delete_item(Key={"connectionId": connection_id})

    def list_connections_for_queue(self, queue_id: str) -> list[ConnectionRecord]:
        items: list[dict[str, Any]] = []
        kwargs: dict[str, Any] = {
            "IndexName": "queue-index",
            "KeyConditionExpression": Key("queueId").eq(queue_id),
        }
        while True:
            resp = self._table.query(**kwargs)
            items.extend(resp.get("Items", []))
            last_key = resp.get("LastEvaluatedKey")
            if not last_key:
                break
            kwargs["ExclusiveStartKey"] = last_key
        return [
            ConnectionRecord(
                connection_id=str(item["connectionId"]),
                queue_id=str(item["queueId"]),
                token_id=item.get("tokenId"),
                ttl=int(item.get("ttl", 0)),
            )
            for item in items
        ]
