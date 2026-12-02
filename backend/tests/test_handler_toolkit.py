import base64
import json

import pytest

from waitless.common.auth import get_current_user
from waitless.common.errors import UnauthorizedError, map_error_to_http
from waitless.common.http import handle_http, json_response, parse_event
from waitless.common.wiring import reset_memory_repo, wire
from waitless.domain.errors import (
    ConflictError,
    ForbiddenError,
    InvalidTransitionError,
    NotFoundError,
    QueueClosedError,
    QueueFullError,
    ValidationError,
)
from waitless.repositories.memory import InMemoryRepository


def test_parse_event_extracts_fields_and_base64_json() -> None:
    encoded = base64.b64encode(json.dumps({"visitorName": "Asha"}).encode()).decode()
    req = parse_event(
        {
            "rawPath": "/queues/q-1/tokens",
            "pathParameters": {"queueId": "q-1"},
            "queryStringParameters": {"days": "7"},
            "headers": {"X-Dev-User": "staff-1"},
            "requestContext": {"requestId": "req-1", "http": {"method": "post"}},
            "body": encoded,
            "isBase64Encoded": True,
        }
    )
    assert req.method == "POST"
    assert req.path == "/queues/q-1/tokens"
    assert req.path_params == {"queueId": "q-1"}
    assert req.query == {"days": "7"}
    assert req.header("x-dev-user") == "staff-1"
    assert req.body == {"visitorName": "Asha"}


def test_parse_event_rejects_bad_json_and_non_object() -> None:
    with pytest.raises(ValidationError):
        parse_event({"body": "{not-json"})
    with pytest.raises(ValidationError):
        parse_event({"body": '["list"]'})


@pytest.mark.parametrize(
    ("exc", "expected_status"),
    [
        (ValidationError("bad"), 400),
        (UnauthorizedError("no auth"), 401),
        (ForbiddenError("not yours"), 403),
        (NotFoundError("missing"), 404),
        (ConflictError("race"), 409),
        (InvalidTransitionError("bad move"), 409),
        (QueueClosedError("paused"), 409),
        (QueueFullError("full"), 429),
        (RuntimeError("secret db stacktrace"), 500),
    ],
)
def test_error_mapping_and_no_internal_leak(exc: Exception, expected_status: int) -> None:
    status, code, msg = map_error_to_http(exc)
    assert status == expected_status
    if expected_status == 500:
        assert code == "INTERNAL_ERROR"
        assert "secret" not in msg


def test_handle_http_adds_cors_and_handles_options_and_errors() -> None:
    preflight = handle_http(
        {"requestContext": {"http": {"method": "OPTIONS"}}, "rawPath": "/queues/q-1"},
        lambda _req: json_response(200, {}),
    )
    assert preflight["statusCode"] == 204
    assert "Access-Control-Allow-Origin" in preflight["headers"]

    boom = handle_http(
        {"requestContext": {"http": {"method": "GET"}}, "rawPath": "/queues/q-1"},
        lambda _req: (_ for _ in ()).throw(RuntimeError("secret leak")),
    )
    assert boom["statusCode"] == 500
    assert "secret leak" not in boom["body"]


def test_get_current_user_in_cognito_and_dev_modes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_MODE", "cognito")
    event = {
        "requestContext": {"authorizer": {"jwt": {"claims": {"sub": "user-123"}}}},
        "headers": {"X-Dev-User": "spoofed"},
    }
    assert get_current_user(event) == "user-123"
    with pytest.raises(UnauthorizedError):
        get_current_user({"headers": {"X-Dev-User": "spoofed"}})

    monkeypatch.setenv("AUTH_MODE", "dev")
    assert get_current_user({"headers": {"x-dev-user": "dev-staff-1"}}) == "dev-staff-1"
    with pytest.raises(UnauthorizedError):
        get_current_user({"headers": {}})


def test_wire_defaults_to_memory_repo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("STORAGE_BACKEND", raising=False)
    reset_memory_repo()
    svc = wire()
    q = svc.create_queue("staff-1", "Clinic", "City Clinic")
    assert isinstance(svc._repo, InMemoryRepository)
    assert wire().list_my_queues("staff-1")[0].queue_id == q.queue_id
