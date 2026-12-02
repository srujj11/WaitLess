import json
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from dev_server import create_server, seed_demo_data
from waitless.common.wiring import reset_memory_repo


def _http_json(
    url: str,
    *,
    method: str = "GET",
    body: dict | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req_headers = dict(headers or {})
    if body is not None:
        req_headers["Content-Type"] = "application/json"
    req = Request(url, data=data, headers=req_headers, method=method)
    try:
        with urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


@pytest.fixture
def live_dev_server(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("STORAGE_BACKEND", "memory")
    monkeypatch.setenv("AUTH_MODE", "dev")
    reset_memory_repo()

    server = create_server(host="127.0.0.1", port=0)
    seed_demo_data()
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_dev_server_end_to_end_http_flow(live_dev_server: str) -> None:
    base = live_dev_server

    status, queue = _http_json(f"{base}/queues/demo-clinic")
    assert status == 200
    assert queue["name"] == "Dr. Rao"
    assert queue["waitingCount"] == 3

    # Unauthenticated staff call returns 401
    unauth_status, _ = _http_json(f"{base}/my/queues")
    assert unauth_status == 401

    # Visitor joins
    join_status, joined = _http_json(
        f"{base}/queues/demo-clinic/tokens",
        method="POST",
        body={"visitorName": "Esha"},
    )
    assert join_status == 201
    assert joined["displayCode"] == "A-004"

    # Staff calls next (priority A-003 goes first), starts, completes
    staff_headers = {"X-Dev-User": "dev-staff-1"}
    call_status, called = _http_json(
        f"{base}/queues/demo-clinic/call-next",
        method="POST",
        headers=staff_headers,
    )
    assert call_status == 200
    called_id = called["token"]["tokenId"]
    assert called["token"]["displayCode"] == "A-003"

    start_status, started = _http_json(
        f"{base}/tokens/{called_id}/start",
        method="POST",
        headers=staff_headers,
    )
    assert start_status == 200
    assert started["status"] == "SERVING"

    done_status, completed = _http_json(
        f"{base}/tokens/{called_id}/complete",
        method="POST",
        headers=staff_headers,
    )
    assert done_status == 200
    assert completed["status"] == "COMPLETED"
