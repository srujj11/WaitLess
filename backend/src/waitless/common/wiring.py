"""Service wiring from environment variables (in-memory vs DynamoDB)."""

from __future__ import annotations

import os

from waitless.common.clock import Clock
from waitless.domain.broadcaster import Broadcaster, NoOpBroadcaster
from waitless.domain.service import QueueService
from waitless.repositories.base import QueueRepository
from waitless.repositories.connections import (
    ConnectionRepository,
    InMemoryConnectionRepository,
)
from waitless.repositories.memory import InMemoryRepository

_MEMORY_REPO = InMemoryRepository()
_MEMORY_CONN_REPO = InMemoryConnectionRepository()


def reset_memory_repo() -> None:
    """Clear shared in-memory repositories (used in tests)."""
    global _MEMORY_REPO, _MEMORY_CONN_REPO
    _MEMORY_REPO = InMemoryRepository()
    _MEMORY_CONN_REPO = InMemoryConnectionRepository()


def get_repository() -> QueueRepository:
    """Select the queue repository backend from STORAGE_BACKEND env var."""
    backend = os.environ.get("STORAGE_BACKEND", "memory").strip().lower()
    if backend == "dynamodb":
        from waitless.repositories.dynamodb import DynamoRepository

        return DynamoRepository()
    return _MEMORY_REPO


def get_connection_repository() -> ConnectionRepository:
    """Select the WebSocket connection repository from STORAGE_BACKEND env var."""
    backend = os.environ.get("STORAGE_BACKEND", "memory").strip().lower()
    if backend == "dynamodb":
        from waitless.repositories.connections import DynamoConnectionRepository

        return DynamoConnectionRepository()
    return _MEMORY_CONN_REPO


def get_broadcaster() -> Broadcaster:
    """Build WebSocketBroadcaster when WAITLESS_WS_ENDPOINT is configured."""
    endpoint = os.environ.get("WAITLESS_WS_ENDPOINT", "").strip()
    if endpoint:
        from waitless.common.broadcast import WebSocketBroadcaster

        return WebSocketBroadcaster(
            connections=get_connection_repository(),
            endpoint_url=endpoint,
        )
    return NoOpBroadcaster()


def wire(
    *,
    repo: QueueRepository | None = None,
    clock: Clock | None = None,
    broadcaster: Broadcaster | None = None,
) -> QueueService:
    """Construct a QueueService using explicit overrides or environment config."""
    return QueueService(
        repo or get_repository(),
        clock or Clock(),
        broadcaster or get_broadcaster(),
    )
