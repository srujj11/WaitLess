"""Tests for DynamoDB Streams email notifier (called + near-turn + idempotency)."""

from datetime import UTC, datetime

from waitless.common.clock import FakeClock
from waitless.common.wiring import wire
from waitless.domain.models import TokenStatus
from waitless.handlers.notifier import EmailMessage, process_stream_event
from waitless.repositories.memory import InMemoryRepository


class _RecordingEmailSender:
    def __init__(self, *, fail_addresses: set[str] | None = None) -> None:
        self.fail_addresses = fail_addresses or set()
        self.sent: list[tuple[str, EmailMessage]] = []

    def send_email(self, *, to_address: str, message: EmailMessage) -> None:
        if to_address in self.fail_addresses:
            raise RuntimeError(f"SES rejected {to_address}")
        self.sent.append((to_address, message))


def _ddb_token_image(
    *,
    token_id: str,
    queue_id: str,
    queue_date: str,
    number: int,
    display_code: str,
    status: str,
    email: str | None = None,
) -> dict:
    image = {
        "queueDay": {"S": f"{queue_id}#{queue_date}"},
        "number": {"N": str(number)},
        "tokenId": {"S": token_id},
        "queueId": {"S": queue_id},
        "queueDate": {"S": queue_date},
        "displayCode": {"S": display_code},
        "status": {"S": status},
        "notifiedNear": {"BOOL": False},
        "notifiedCalled": {"BOOL": False},
    }
    if email:
        image["visitorEmail"] = {"S": email}
    return image


def test_notifier_sends_called_and_near_turn_emails_idempotently() -> None:
    clock = FakeClock(datetime(2026, 5, 1, 9, 0, tzinfo=UTC))
    repo = InMemoryRepository()
    svc = wire(repo=repo, clock=clock)
    queue = svc.create_queue("staff-1", "OPD Desk", "City Clinic")

    t1 = svc.join_queue(queue.queue_id, "Asha", "asha@example.com").token
    svc.join_queue(queue.queue_id, "NoEmailVisitor", None)
    t3 = svc.join_queue(queue.queue_id, "Bala", "bala@example.com").token
    t4 = svc.join_queue(queue.queue_id, "Chitra", "chitra@example.com").token
    t5 = svc.join_queue(queue.queue_id, "Dev", "dev@example.com").token

    # Call t1 -> t3/t4/t5 sit within <= 3 ahead
    called_t1 = svc.call_next(queue.queue_id, "staff-1")
    assert called_t1 is not None

    event = {
        "Records": [
            {
                "eventName": "MODIFY",
                "dynamodb": {
                    "OldImage": _ddb_token_image(
                        token_id=t1.token_id,
                        queue_id=queue.queue_id,
                        queue_date=t1.queue_date,
                        number=t1.number,
                        display_code=t1.display_code,
                        status=TokenStatus.WAITING.value,
                        email="asha@example.com",
                    ),
                    "NewImage": _ddb_token_image(
                        token_id=t1.token_id,
                        queue_id=queue.queue_id,
                        queue_date=t1.queue_date,
                        number=t1.number,
                        display_code=t1.display_code,
                        status=TokenStatus.CALLED.value,
                        email="asha@example.com",
                    ),
                },
            }
        ]
    }

    sender = _RecordingEmailSender()
    sent_count = process_stream_event(
        event,
        repo=repo,
        sender=sender,
        near_threshold=2,  # catches 0, 1, 2 ahead -> t2 (no email), t3 (1 ahead), t4 (2 ahead)
        frontend_url="https://app.waitless.example.com",
    )

    assert sent_count == 3
    recipients = [(addr, msg.subject) for addr, msg in sender.sent]
    assert recipients == [
        ("asha@example.com", "It's your turn at OPD Desk (A-001)"),
        ("bala@example.com", "Almost your turn at OPD Desk (A-003)"),
        ("chitra@example.com", "Almost your turn at OPD Desk (A-004)"),
    ]
    # Every email contains ticket link and zero tracking pixels
    for addr, msg in sender.sent:
        assert "<img" not in msg.html_body.lower()
        assert "https://app.waitless.example.com/t/" in msg.text_body
        assert addr

    # t5 was 3 ahead (> threshold 2) so should not have received near email yet
    reloaded_t5 = repo.get_token(t5.token_id)
    assert reloaded_t5 is not None and not reloaded_t5.notified_near

    # Replaying the exact same DynamoDB Stream batch sends ZERO duplicate emails
    replay_count = process_stream_event(
        event,
        repo=repo,
        sender=sender,
        near_threshold=2,
        frontend_url="https://app.waitless.example.com",
    )
    assert replay_count == 0
    assert len(sender.sent) == 3

    # Also verify claim flags are persisted
    reloaded_t3 = repo.get_token(t3.token_id)
    reloaded_t4 = repo.get_token(t4.token_id)
    assert reloaded_t3 is not None and reloaded_t3.notified_near is True
    assert reloaded_t4 is not None and reloaded_t4.notified_near is True


def test_notifier_isolates_ses_failures_without_crashing_stream() -> None:
    clock = FakeClock(datetime(2026, 5, 1, 9, 0, tzinfo=UTC))
    repo = InMemoryRepository()
    svc = wire(repo=repo, clock=clock)
    queue = svc.create_queue("staff-1", "Lab", "City Clinic")
    t1 = svc.join_queue(queue.queue_id, "Broken", "unverified@example.com").token
    t2 = svc.join_queue(queue.queue_id, "Valid", "verified@example.com").token
    svc.call_next(queue.queue_id, "staff-1")

    event = {
        "Records": [
            {
                "eventName": "MODIFY",
                "dynamodb": {
                    "OldImage": _ddb_token_image(
                        token_id=t1.token_id,
                        queue_id=queue.queue_id,
                        queue_date=t1.queue_date,
                        number=t1.number,
                        display_code=t1.display_code,
                        status=TokenStatus.WAITING.value,
                        email="unverified@example.com",
                    ),
                    "NewImage": _ddb_token_image(
                        token_id=t1.token_id,
                        queue_id=queue.queue_id,
                        queue_date=t1.queue_date,
                        number=t1.number,
                        display_code=t1.display_code,
                        status=TokenStatus.CALLED.value,
                        email="unverified@example.com",
                    ),
                },
            }
        ]
    }
    sender = _RecordingEmailSender(fail_addresses={"unverified@example.com"})
    sent_count = process_stream_event(event, repo=repo, sender=sender)

    # t1 failed gracefully, t2 still received near-turn notification
    assert sent_count == 1
    assert [addr for addr, _ in sender.sent] == ["verified@example.com"]
    assert repo.get_token(t2.token_id) is not None
