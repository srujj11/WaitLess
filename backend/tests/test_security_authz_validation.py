"""Authorization isolation, input size limits, and PII omission tests."""

import json

import pytest

from waitless.common.wiring import reset_memory_repo
from waitless.handlers.public import lambda_handler as public_handler
from waitless.handlers.realtime import handle_websocket_event
from waitless.handlers.staff import lambda_handler as staff_handler


def _http_event(
    method: str,
    path: str,
    *,
    body: str | dict | None = None,
    user: str | None = "staff-owner",
) -> dict:
    headers = {"X-Dev-User": user} if user is not None else {}
    raw_body = body if isinstance(body, str) else (json.dumps(body) if body is not None else None)
    return {
        "rawPath": path,
        "headers": headers,
        "requestContext": {"requestId": "sec-req", "http": {"method": method}},
        "body": raw_body,
    }


@pytest.fixture(autouse=True)
def _clean(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STORAGE_BACKEND", "memory")
    monkeypatch.setenv("AUTH_MODE", "dev")
    reset_memory_repo()


def test_staff_b_cannot_call_start_complete_skip_or_recall_staff_a_tokens() -> None:
    created = staff_handler(
        _http_event("POST", "/queues", body={"name": "Clinic", "orgName": "Org"})
    )
    queue_id = json.loads(created["body"])["queueId"]

    joined = public_handler(
        _http_event(
            "POST",
            f"/queues/{queue_id}/tokens",
            body={"visitorName": "Asha", "visitorEmail": "asha@example.com"},
            user=None,
        )
    )
    assert joined["statusCode"] == 201
    token_id = json.loads(joined["body"])["tokenId"]

    # Cross-tenant staff call-next blocked
    r_call = staff_handler(
        _http_event("POST", f"/queues/{queue_id}/call-next", user="attacker-staff")
    )
    assert r_call["statusCode"] == 403

    # Owner calls token legitimately
    called = staff_handler(
        _http_event("POST", f"/queues/{queue_id}/call-next", user="staff-owner")
    )
    assert called["statusCode"] == 200

    # Cross-tenant start, complete, skip, recall all return 403
    for action in ("start", "complete", "skip", "recall"):
        denied = staff_handler(
            _http_event("POST", f"/tokens/{token_id}/{action}", user="attacker-staff")
        )
        assert denied["statusCode"] == 403

    # Public queue and token endpoints never leak visitorEmail
    pub_queue = json.loads(
        public_handler(_http_event("GET", f"/queues/{queue_id}", user=None))["body"]
    )
    pub_token = json.loads(
        public_handler(_http_event("GET", f"/tokens/{token_id}", user=None))["body"]
    )
    assert "visitorEmail" not in pub_token
    assert "asha@example.com" not in json.dumps(pub_queue)
    assert "asha@example.com" not in json.dumps(pub_token)


def test_oversized_http_and_websocket_payloads_rejected() -> None:
    huge_http = json.dumps({"name": "A" * 40000, "orgName": "Org"})
    resp = staff_handler(_http_event("POST", "/queues", body=huge_http))
    assert resp["statusCode"] == 400
    assert json.loads(resp["body"])["error"]["code"] == "VALIDATION_ERROR"

    huge_ws = json.dumps({"action": "subscribe", "queueId": "q_" + ("x" * 5000)})
    ws_resp = handle_websocket_event(
        {
            "requestContext": {"routeKey": "subscribe", "connectionId": "conn-1"},
            "body": huge_ws,
        }
    )
    assert ws_resp["statusCode"] == 400
