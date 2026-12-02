import json
from datetime import UTC, datetime

import pytest

from waitless.common.clock import FakeClock
from waitless.common.wiring import reset_memory_repo, wire
from waitless.domain.models import QueueStatus
from waitless.handlers.public import lambda_handler


def _event(
    method: str,
    path: str,
    *,
    body: dict | str | None = None,
    headers: dict[str, str] | None = None,
) -> dict:
    return {
        "rawPath": path,
        "headers": headers or {},
        "requestContext": {"requestId": "test-req", "http": {"method": method}},
        "body": json.dumps(body) if isinstance(body, dict) else body,
    }


@pytest.fixture(autouse=True)
def _clean_repo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STORAGE_BACKEND", "memory")
    reset_memory_repo()


def test_public_queue_join_status_and_cancel_flow() -> None:
    svc = wire(clock=FakeClock(datetime(2026, 12, 2, 5, 0, tzinfo=UTC)))
    queue = svc.create_queue("staff-1", "Dr. Rao", "City Clinic", prefix="A")

    join_resp = lambda_handler(
        _event(
            "POST",
            f"/queues/{queue.queue_id}/tokens",
            body={"visitorName": "Asha", "visitorEmail": "asha@example.com"},
        )
    )
    assert join_resp["statusCode"] == 201
    token_data = json.loads(join_resp["body"])
    assert token_data["displayCode"] == "A-001"
    assert token_data["position"] == 1
    assert "visitorEmail" not in token_data

    # Public queue endpoint must not leak visitor names or emails
    q_resp = lambda_handler(_event("GET", f"/queues/{queue.queue_id}"))
    assert q_resp["statusCode"] == 200
    assert "Asha" not in q_resp["body"]
    assert "asha@example.com" not in q_resp["body"]
    q_data = json.loads(q_resp["body"])
    assert q_data["waitingCount"] == 1
    assert q_data["nextUp"] == ["A-001"]

    t_resp = lambda_handler(_event("GET", f"/tokens/{token_data['tokenId']}"))
    assert t_resp["statusCode"] == 200
    assert json.loads(t_resp["body"])["status"] == "WAITING"

    cancel_resp = lambda_handler(
        _event("POST", f"/tokens/{token_data['tokenId']}/cancel")
    )
    assert cancel_resp["statusCode"] == 200
    assert json.loads(cancel_resp["body"])["status"] == "CANCELLED"

    # Double cancel returns 409
    double_cancel = lambda_handler(
        _event("POST", f"/tokens/{token_data['tokenId']}/cancel")
    )
    assert double_cancel["statusCode"] == 409


def test_join_queue_idempotency_key_returns_existing_token() -> None:
    svc = wire()
    queue = svc.create_queue("staff-1", "Dr. Rao", "City Clinic", prefix="A")
    req = _event(
        "POST",
        f"/queues/{queue.queue_id}/tokens",
        body={"visitorName": "Asha", "isPriority": False},
        headers={"Idempotency-Key": "tap-123"},
    )

    first = lambda_handler(req)
    second = lambda_handler(req)

    assert first["statusCode"] == 201
    assert second["statusCode"] == 200
    assert json.loads(first["body"])["tokenId"] == json.loads(second["body"])["tokenId"]
    assert svc.get_queue_status(queue.queue_id).waiting_count == 1


def test_public_endpoints_error_cases() -> None:
    svc = wire()
    paused = svc.create_queue("staff-1", "Lab", "City Clinic")
    svc.set_queue_status(paused.queue_id, "staff-1", QueueStatus.PAUSED)

    assert lambda_handler(_event("GET", "/queues/unknown"))["statusCode"] == 404
    assert lambda_handler(_event("GET", "/tokens/unknown"))["statusCode"] == 404
    assert (
        lambda_handler(
            _event("POST", f"/queues/{paused.queue_id}/tokens", body="{bad-json")
        )["statusCode"]
        == 400
    )
    assert (
        lambda_handler(
            _event(
                "POST",
                f"/queues/{paused.queue_id}/tokens",
                body={"visitorName": "Asha"},
            )
        )["statusCode"]
        == 409
    )
