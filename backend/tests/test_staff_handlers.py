import json

import pytest

from waitless.common.wiring import reset_memory_repo, wire
from waitless.handlers.staff import lambda_handler


def _event(
    method: str,
    path: str,
    *,
    body: dict | None = None,
    user: str | None = "staff-1",
) -> dict:
    headers = {"X-Dev-User": user} if user is not None else {}
    return {
        "rawPath": path,
        "headers": headers,
        "requestContext": {"requestId": "staff-req", "http": {"method": method}},
        "body": json.dumps(body) if body is not None else None,
    }


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STORAGE_BACKEND", "memory")
    monkeypatch.setenv("AUTH_MODE", "dev")
    reset_memory_repo()


def test_staff_create_list_patch_tokens_and_summary() -> None:
    create_resp = lambda_handler(
        _event(
            "POST",
            "/queues",
            body={"name": "Dr. Rao", "orgName": "City Clinic", "prefix": "A"},
        )
    )
    assert create_resp["statusCode"] == 201
    q = json.loads(create_resp["body"])
    qid = q["queueId"]

    mine = lambda_handler(_event("GET", "/my/queues"))
    assert mine["statusCode"] == 200
    assert [item["queueId"] for item in json.loads(mine["body"])["queues"]] == [qid]

    patched = lambda_handler(
        _event("PATCH", f"/queues/{qid}", body={"status": "PAUSED", "maxWaiting": 40})
    )
    assert patched["statusCode"] == 200
    assert json.loads(patched["body"])["status"] == "PAUSED"
    assert json.loads(patched["body"])["maxWaiting"] == 40

    # Re-open and join one visitor via service
    lambda_handler(_event("PATCH", f"/queues/{qid}", body={"status": "OPEN"}))
    wire().join_queue(qid, "Asha", "asha@example.com")

    tokens_resp = lambda_handler(_event("GET", f"/queues/{qid}/tokens"))
    assert tokens_resp["statusCode"] == 200
    tokens_body = json.loads(tokens_resp["body"])
    assert len(tokens_body["tokens"]) == 1
    assert tokens_body["tokens"][0]["visitorName"] == "Asha"
    assert tokens_body["tokens"][0]["hasEmail"] is True

    summary_resp = lambda_handler(_event("GET", f"/queues/{qid}/summary"))
    assert summary_resp["statusCode"] == 200
    assert json.loads(summary_resp["body"])["waiting"] == 1


def test_staff_queue_endpoints_require_auth_and_ownership() -> None:
    assert lambda_handler(_event("GET", "/my/queues", user=None))["statusCode"] == 401

    created = json.loads(
        lambda_handler(
            _event("POST", "/queues", body={"name": "Lab", "orgName": "City Clinic"})
        )["body"]
    )
    qid = created["queueId"]

    for method, path, body in [
        ("PATCH", f"/queues/{qid}", {"status": "CLOSED"}),
        ("GET", f"/queues/{qid}/tokens", None),
        ("GET", f"/queues/{qid}/summary", None),
    ]:
        resp = lambda_handler(_event(method, path, body=body, user="other-staff"))
        assert resp["statusCode"] == 403


def test_patch_queue_rejects_invalid_status() -> None:
    created = json.loads(
        lambda_handler(
            _event("POST", "/queues", body={"name": "Lab", "orgName": "City Clinic"})
        )["body"]
    )
    resp = lambda_handler(
        _event("PATCH", f"/queues/{created['queueId']}", body={"status": "BROKEN"})
    )
    assert resp["statusCode"] == 400


def test_staff_token_actions_lifecycle_and_ownership() -> None:
    created = json.loads(
        lambda_handler(
            _event("POST", "/queues", body={"name": "Dr. Rao", "orgName": "City Clinic"})
        )["body"]
    )
    qid = created["queueId"]

    # Empty queue call-next returns token: None
    empty_call = lambda_handler(_event("POST", f"/queues/{qid}/call-next"))
    assert empty_call["statusCode"] == 200
    assert json.loads(empty_call["body"]) == {"token": None}

    t1 = wire().join_queue(qid, "Asha").token

    # Another owner gets 403
    assert (
        lambda_handler(_event("POST", f"/queues/{qid}/call-next", user="other"))[
            "statusCode"
        ]
        == 403
    )

    # Call -> Skip -> Recall -> Start -> Complete
    called = lambda_handler(_event("POST", f"/queues/{qid}/call-next"))
    assert called["statusCode"] == 200
    assert json.loads(called["body"])["token"]["status"] == "CALLED"

    # Unauthenticated token action gets 401
    assert (
        lambda_handler(_event("POST", f"/tokens/{t1.token_id}/start", user=None))[
            "statusCode"
        ]
        == 401
    )
    # Wrong owner on token action gets 403
    assert (
        lambda_handler(_event("POST", f"/tokens/{t1.token_id}/start", user="other"))[
            "statusCode"
        ]
        == 403
    )

    skipped = lambda_handler(_event("POST", f"/tokens/{t1.token_id}/skip"))
    assert skipped["statusCode"] == 200
    assert json.loads(skipped["body"])["status"] == "SKIPPED"

    recalled = lambda_handler(_event("POST", f"/tokens/{t1.token_id}/recall"))
    assert recalled["statusCode"] == 200
    assert json.loads(recalled["body"])["status"] == "CALLED"

    started = lambda_handler(_event("POST", f"/tokens/{t1.token_id}/start"))
    assert started["statusCode"] == 200
    assert json.loads(started["body"])["status"] == "SERVING"

    completed = lambda_handler(_event("POST", f"/tokens/{t1.token_id}/complete"))
    assert completed["statusCode"] == 200
    assert json.loads(completed["body"])["status"] == "COMPLETED"

    # Invalid transition after COMPLETED returns 409
    assert (
        lambda_handler(_event("POST", f"/tokens/{t1.token_id}/recall"))["statusCode"]
        == 409
    )
