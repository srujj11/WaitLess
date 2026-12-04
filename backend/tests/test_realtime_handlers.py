import json
from datetime import UTC, datetime

import pytest

from waitless.common.clock import FakeClock
from waitless.common.wiring import get_connection_repository, reset_memory_repo, wire
from waitless.handlers.realtime import lambda_handler


def _ws_event(
    route_key: str,
    connection_id: str = "conn-1",
    body: dict | str | None = None,
) -> dict:
    return {
        "requestContext": {
            "routeKey": route_key,
            "connectionId": connection_id,
        },
        "body": json.dumps(body) if isinstance(body, dict) else body,
    }


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STORAGE_BACKEND", "memory")
    reset_memory_repo()


def test_websocket_connect_subscribe_ping_and_disconnect_flow() -> None:
    svc = wire(clock=FakeClock(datetime(2026, 12, 4, 10, 0, tzinfo=UTC)))
    q = svc.create_queue("staff-1", "Dr. Rao", "City Clinic")

    assert lambda_handler(_ws_event("$connect", "conn-1"))["statusCode"] == 200

    sub = lambda_handler(
        _ws_event(
            "subscribe",
            "conn-1",
            {"action": "subscribe", "queueId": q.queue_id, "tokenId": "tok-1"},
        )
    )
    assert sub["statusCode"] == 200
    assert json.loads(sub["body"])["type"] == "subscribed"

    conns = get_connection_repository().list_connections_for_queue(q.queue_id)
    assert len(conns) == 1
    assert conns[0].connection_id == "conn-1"
    assert conns[0].token_id == "tok-1"

    pong = lambda_handler(_ws_event("ping", "conn-1", {"action": "ping"}))
    assert pong["statusCode"] == 200
    assert json.loads(pong["body"]) == {"type": "pong"}

    disc = lambda_handler(_ws_event("$disconnect", "conn-1"))
    assert disc["statusCode"] == 200
    assert get_connection_repository().list_connections_for_queue(q.queue_id) == []


def test_websocket_subscribe_validates_payload_size_and_existing_queue() -> None:
    assert (
        lambda_handler(_ws_event("subscribe", "conn-1", "{bad-json"))["statusCode"]
        == 400
    )
    assert (
        lambda_handler(_ws_event("subscribe", "conn-1", "x" * 5000))["statusCode"]
        == 400
    )
    assert (
        lambda_handler(
            _ws_event("subscribe", "conn-1", {"action": "subscribe", "queueId": "missing"})
        )["statusCode"]
        == 404
    )
    assert (
        lambda_handler(_ws_event("$default", "conn-1", {"action": "bogus"}))[
            "statusCode"
        ]
        == 400
    )
