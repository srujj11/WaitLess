"""Service wiring from environment variables (in-memory vs DynamoDB)."""

from __future__ import annotations

import os

from waitless.common.clock import Clock
from waitless.domain.service import QueueService
from waitless.repositories.base import QueueRepository
from waitless.repositories.memory import InMemoryRepository

_MEMORY_REPO = InMemoryRepository()


def reset_memory_repo() -> None:
    """Clear the shared in-memory repository (used in tests)."""
    global _MEMORY_REPO
    _MEMORY_REPO = InMemoryRepository()


def get_repository() -> QueueRepository:
    """Select the repository backend from STORAGE_BACKEND env var."""
    backend = os.environ.get("STORAGE_BACKEND", "memory").strip().lower()
    if backend == "dynamodb":
        from waitless.repositories.dynamodb import DynamoRepository

        return DynamoRepository()
    return _MEMORY_REPO


def wire(
    *,
    repo: QueueRepository | None = None,
    clock: Clock | None = None,
) -> QueueService:
    """Construct a QueueService using explicit overrides or environment config."""
    return QueueService(repo or get_repository(), clock or Clock())
