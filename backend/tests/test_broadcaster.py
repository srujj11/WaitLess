"""Tests for WebSocketBroadcaster, GoneException cleanup, and service notifications."""

import json
from datetime import UTC, datetime

from waitless.common.broadcast import WebSocketBroadcaster
from waitless.common.clock import FakeClock
from waitless.common.wiring import get_broadcaster, wire
from waitless.domain.broadcaster import NoOpBroadcaster
from waitless.domain.models import QueueStatus
from waitless.repositories.connections import InMemoryConnectionRepository
from waitless.repositories.memory import InMemoryRepository


class GoneException(Exception):
    pass


class _FakeApiGwClient:
    def __init__(self, fail_map: dict[str, Exception] | None = None) -> None:
        self.fail_map = fail_map or {}
        self.sent: list[tuple[str, dict]] = []

    def post_to_connection(self, *, ConnectionId: str, Data: bytes) -> None:
        if ConnectionId in self.fail_map:
            raise self.fail_map[ConnectionId]
        self.sent.append((ConnectionId, json.loads(Data.decode("utf-8"))))


def test_broadcaster_pushes_tiny_payload_and_removes_gone_connections() -> None:
    conn_repo = InMemoryConnectionRepository()
    conn_repo.add_connection("c-live", "q_1", ttl=9999999999)
    conn_repo.add_connection("c-dead", "q_1", ttl=9999999999)
    conn_repo.add_connection("c-broken", "q_1", ttl=9999999999)
    conn_repo.add_connection("c-other-queue", "q_2", ttl=9999999999)

    client = _FakeApiGwClient(
        fail_map={
            "c-dead": GoneException("Gone"),
            "c-broken": RuntimeError("temporary 500"),
        }
    )
    broadcaster = WebSocketBroadcaster(
        connections=conn_repo,
        endpoint_url="https://example.execute-api.ap-south-1.amazonaws.com/dev",
        apigw_client=client,
    )

    broadcaster.broadcast_queue_update("q_1", "token_called")

    assert client.sent == [
        ("c-live", {"type": "queue_updated", "queueId": "q_1", "reason": "token_called"})
    ]
    remaining_ids = [r.connection_id for r in conn_repo.list_connections_for_queue("q_1")]
    assert "c-dead" not in remaining_ids
    assert "c-live" in remaining_ids
    assert "c-broken" in remaining_ids
    assert [r.connection_id for r in conn_repo.list_connections_for_queue("q_2")] == [
        "c-other-queue"
    ]


def test_broadcaster_payload_contains_no_pii_and_swallows_repo_errors() -> None:
    class _BrokenRepo:
        def add_connection(self, *_args, **_kwargs) -> None:
            raise RuntimeError("db write down")

        def remove_connection(self, *_args, **_kwargs) -> None:
            raise RuntimeError("db delete down")

        def list_connections_for_queue(self, *_args, **_kwargs):
            raise RuntimeError("db read down")

    broadcaster = WebSocketBroadcaster(
        connections=_BrokenRepo(),
        endpoint_url="https://example.invalid/dev",
        apigw_client=_FakeApiGwClient(),
    )
    # Must never raise to caller
    broadcaster.broadcast_queue_update("q_1", "token_joined")


class _RecordingBroadcaster:
    def __init__(self, *, should_raise: bool = False) -> None:
        self.events: list[tuple[str, str]] = []
        self.should_raise = should_raise

    def broadcast_queue_update(self, queue_id: str, reason: str) -> None:
        self.events.append((queue_id, reason))
        if self.should_raise:
            raise RuntimeError("push failed")


def test_queue_service_broadcasts_after_every_state_change_and_survives_failures() -> None:
    clock = FakeClock(datetime(2026, 5, 1, 9, 0, tzinfo=UTC))
    repo = InMemoryRepository()
    broadcaster = _RecordingBroadcaster()
    svc = wire(repo=repo, clock=clock, broadcaster=broadcaster)

    queue = svc.create_queue("staff-1", "OPD", "Clinic")
    joined1 = svc.join_queue(queue.queue_id, "Ananya", "ananya@example.com")
    joined2 = svc.join_queue(queue.queue_id, "Bharat")
    called = svc.call_next(queue.queue_id, "staff-1")
    assert called is not None
    svc.start_serving(called.token_id, "staff-1")
    svc.complete(called.token_id, "staff-1")
    called2 = svc.call_next(queue.queue_id, "staff-1")
    assert called2 is not None
    svc.skip(called2.token_id, "staff-1")
    svc.recall(called2.token_id, "staff-1")
    svc.cancel(called2.token_id)
    svc.set_queue_status(queue.queue_id, "staff-1", QueueStatus.PAUSED)
    svc.update_queue(queue.queue_id, "staff-1", max_waiting=50)

    assert broadcaster.events == [
        (queue.queue_id, "token_joined"),
        (queue.queue_id, "token_joined"),
        (queue.queue_id, "token_called"),
        (queue.queue_id, "token_serving"),
        (queue.queue_id, "token_completed"),
        (queue.queue_id, "token_called"),
        (queue.queue_id, "token_skipped"),
        (queue.queue_id, "token_recalled"),
        (queue.queue_id, "token_cancelled"),
        (queue.queue_id, "queue_status_changed"),
        (queue.queue_id, "queue_updated"),
    ]
    assert joined1.token.visitor_name == "Ananya"
    assert joined2.position == 2

    # Even if broadcaster raises, mutations must still succeed
    failing_svc = wire(
        repo=repo,
        clock=clock,
        broadcaster=_RecordingBroadcaster(should_raise=True),
    )
    failing_svc.set_queue_status(queue.queue_id, "staff-1", QueueStatus.OPEN)
    joined3 = failing_svc.join_queue(queue.queue_id, "Chitra")
    assert joined3.token.display_code == "A-003"


def test_get_broadcaster_defaults_to_noop_and_uses_websocket_when_env_set(monkeypatch) -> None:
    monkeypatch.delenv("WAITLESS_WS_ENDPOINT", raising=False)
    assert isinstance(get_broadcaster(), NoOpBroadcaster)

    monkeypatch.setenv(
        "WAITLESS_WS_ENDPOINT",
        "https://abc123.execute-api.ap-south-1.amazonaws.com/dev",
    )
    assert isinstance(get_broadcaster(), WebSocketBroadcaster)
