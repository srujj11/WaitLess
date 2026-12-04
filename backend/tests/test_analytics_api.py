"""Tests for GET /queues/{queueId}/analytics across multiple DynamoDB queue days."""

import json
from datetime import UTC, datetime, timedelta

import boto3
from moto import mock_aws
from test_dynamodb_repository import _create_waitless_tables

from waitless.common.clock import FakeClock
from waitless.common.wiring import wire
from waitless.domain.models import TokenStatus
from waitless.handlers.staff import _ANALYTICS_CACHE, lambda_handler
from waitless.repositories.dynamodb import DynamoRepository


def _staff_event(
    method: str,
    path: str,
    *,
    query: dict | None = None,
    user: str | None = "staff-1",
) -> dict:
    headers = {"X-Dev-User": user} if user is not None else {}
    return {
        "rawPath": path,
        "queryStringParameters": query or {},
        "headers": headers,
        "requestContext": {"requestId": "analytics-req", "http": {"method": method}},
        "body": None,
    }


def test_analytics_endpoint_queries_multiple_days_with_moto_and_enforces_auth(monkeypatch) -> None:
    monkeypatch.setenv("AUTH_MODE", "dev")
    monkeypatch.setenv("STORAGE_BACKEND", "memory")
    _ANALYTICS_CACHE.clear()

    with mock_aws():
        ddb = boto3.resource("dynamodb", region_name="ap-south-1")
        _create_waitless_tables(ddb)
        repo = DynamoRepository(dynamodb_resource=ddb)
        clock = FakeClock(datetime(2026, 5, 1, 4, 0, tzinfo=UTC))  # 09:30 IST
        svc = wire(repo=repo, clock=clock)

        queue = svc.create_queue("staff-1", "Dr. Rao", "City Clinic")

        # Day 1 (May 1): 1 completed token (wait 5m, service 4m)
        svc.join_queue(queue.queue_id, "Asha", "asha@example.com")
        clock.advance(minutes=5)
        c1 = svc.call_next(queue.queue_id, "staff-1")
        assert c1 is not None
        svc.start_serving(c1.token_id, "staff-1")
        clock.advance(minutes=4)
        svc.complete(c1.token_id, "staff-1")

        # Day 3 (May 3): 1 skipped token
        clock.set(datetime(2026, 5, 3, 5, 0, tzinfo=UTC))  # 10:30 IST
        svc.join_queue(queue.queue_id, "Bala", "bala@example.com")
        c2 = svc.call_next(queue.queue_id, "staff-1")
        assert c2 is not None
        svc.skip(c2.token_id, "staff-1")

        monkeypatch.setattr("waitless.handlers.staff.wire", lambda: svc)

        # Query 3 days ending May 3
        resp = lambda_handler(
            _staff_event(
                "GET",
                f"/queues/{queue.queue_id}/analytics",
                query={"days": "3"},
            )
        )
        assert resp["statusCode"] == 200
        body = json.loads(resp["body"])
        assert body["days"] == 3
        assert [d["queueDate"] for d in body["daily"]] == [
            "2026-05-01",
            "2026-05-02",
            "2026-05-03",
        ]
        assert body["daily"][0]["served"] == 1
        assert body["daily"][1]["total"] == 0
        assert body["daily"][2]["skipped"] == 1
        assert body["totals"]["total"] == 2
        assert body["totals"]["noShowRate"] == 50.0
        assert body["totals"]["serviceStats"]["avgMinutes"] == 4.0
        assert body["totals"]["waitStats"]["avgMinutes"] == 2.5
        assert 9 in [h["hour"] for h in body["hourly"] if h["count"] > 0]
        assert 10 in [h["hour"] for h in body["hourly"] if h["count"] > 0]

        # Tokens list must strip PII (no visitorEmail, no visitorName)
        for tok in body["tokens"]:
            assert "visitorEmail" not in tok
            assert "visitorName" not in tok

        # Other staff user gets 403
        forbidden = lambda_handler(
            _staff_event(
                "GET",
                f"/queues/{queue.queue_id}/analytics",
                query={"days": "7"},
                user="other-staff",
            )
        )
        assert forbidden["statusCode"] == 403

        # Unauthenticated returns 401
        unauth = lambda_handler(
            _staff_event("GET", f"/queues/{queue.queue_id}/analytics", user=None)
        )
        assert unauth["statusCode"] == 401

        # Invalid days rejected with 400
        bad_days = lambda_handler(
            _staff_event(
                "GET",
                f"/queues/{queue.queue_id}/analytics",
                query={"days": "15"},
            )
        )
        assert bad_days["statusCode"] == 400
        non_int = lambda_handler(
            _staff_event(
                "GET",
                f"/queues/{queue.queue_id}/analytics",
                query={"days": "abc"},
            )
        )
        assert non_int["statusCode"] == 400
        assert TokenStatus.SKIPPED.value == "SKIPPED"
        assert timedelta(days=1).days == 1
