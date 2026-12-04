"""Tests verifying JSON structured logging emits required fields without PII."""

import json
import logging

from waitless.common.logging import log_event, log_request, trace_lambda


def test_structured_logging_emits_json_with_queue_id_and_strips_pii(caplog) -> None:
    with caplog.at_level(logging.INFO, logger="waitless.api"):
        log_event(
            "request_start",
            request_id="req-123",
            route="POST /queues/q_9/tokens",
            queue_id="q_9",
            extra={
                "visitorName": "Asha",
                "visitorEmail": "asha@example.com",
                "email": "asha@example.com",
            },
        )
        log_request(
            request_id="req-123",
            method="POST",
            path="/queues/q_9/tokens",
            status=201,
            duration_ms=12.345,
            queue_id="q_9",
        )
        with trace_lambda(route="schedule:sweeper") as state:
            state["queue_id"] = "q_9"

    assert len(caplog.records) == 4
    records = [json.loads(rec.message) for rec in caplog.records]

    assert records[0]["event"] == "request_start"
    assert records[0]["queue_id"] == "q_9"
    assert "visitorName" not in records[0]
    assert "visitorEmail" not in records[0]
    assert "email" not in records[0]

    assert records[1]["event"] == "request_end"
    assert records[1]["request_id"] == "req-123"
    assert records[1]["route"] == "POST /queues/q_9/tokens"
    assert records[1]["status"] == 201
    assert records[1]["duration_ms"] == 12.35
    assert records[1]["queue_id"] == "q_9"

    assert records[2]["event"] == "lambda_start"
    assert records[3]["event"] == "lambda_end"
    assert records[3]["route"] == "schedule:sweeper"
    assert records[3]["status"] == 200
