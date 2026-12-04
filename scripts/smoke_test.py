"""End-to-end API smoke test script (works against local dev server or AWS API Gateway)."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def _request(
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
        with urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except HTTPError as err:
        raw = err.read().decode("utf-8")
        return err.code, json.loads(raw) if raw else {}


def run_smoke_test(api_url: str, queue_id: str) -> list[str]:
    """Run public + auth-guard smoke checks and return step summaries."""
    base = api_url.rstrip("/")
    results: list[str] = []

    # 1. Public queue lookup
    status, q_body = _request(f"{base}/queues/{queue_id}")
    if status != 200 or q_body.get("queueId") != queue_id:
        raise RuntimeError(f"GET /queues/{queue_id} failed: {status} {q_body}")
    results.append(f"PASS GET /queues/{queue_id} -> 200 ({q_body.get('name')})")

    # 2. Protected staff endpoint rejects unauthenticated caller
    unauth_status, _ = _request(f"{base}/my/queues")
    if unauth_status != 401:
        raise RuntimeError(f"GET /my/queues expected 401, got {unauth_status}")
    results.append("PASS GET /my/queues (no auth) -> 401")

    # 3. Visitor joins with Idempotency-Key and checks status
    idem_key = f"smoke-{uuid.uuid4().hex[:8]}"
    join_status, join_body = _request(
        f"{base}/queues/{queue_id}/tokens",
        method="POST",
        headers={"Idempotency-Key": idem_key},
        body={"visitorName": "Smoke Test"},
    )
    if join_status != 201 or "tokenId" not in join_body:
        raise RuntimeError(f"POST join failed: {join_status} {join_body}")
    token_id = join_body["tokenId"]
    results.append(f"PASS POST /queues/{queue_id}/tokens -> 201 ({join_body.get('displayCode')})")

    # 4. Get token status
    tok_status, tok_body = _request(f"{base}/tokens/{token_id}")
    if tok_status != 200 or tok_body.get("tokenId") != token_id:
        raise RuntimeError(f"GET /tokens/{token_id} failed: {tok_status} {tok_body}")
    results.append(f"PASS GET /tokens/{token_id} -> 200 ({tok_body.get('status')})")

    # 5. Clean up by cancelling the smoke test token
    cancel_status, cancel_body = _request(
        f"{base}/tokens/{token_id}/cancel", method="POST"
    )
    if cancel_status != 200 or cancel_body.get("status") != "CANCELLED":
        raise RuntimeError(f"POST cancel failed: {cancel_status} {cancel_body}")
    results.append(f"PASS POST /tokens/{token_id}/cancel -> 200 (CANCELLED)")

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Run WaitLess API smoke tests.")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--queue-id", default="demo-clinic")
    args = parser.parse_args()

    try:
        steps = run_smoke_test(args.api_url, args.queue_id)
        for line in steps:
            print(line)
        print("SMOKE TEST PASSED")
        return 0
    except Exception as exc:
        print(f"SMOKE TEST FAILED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
