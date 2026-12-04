"""Domain-level broadcast port (no cloud or HTTP SDK dependencies)."""

from typing import Protocol


class Broadcaster(Protocol):
    """Notifies connected clients when a queue's public state changes."""

    def broadcast_queue_update(self, queue_id: str, reason: str) -> None:
        """Send a lightweight queue-changed signal; must never raise to callers."""


class NoOpBroadcaster:
    """Default broadcaster used when WebSocket endpoints are not configured."""

    def broadcast_queue_update(self, queue_id: str, reason: str) -> None:
        return None
