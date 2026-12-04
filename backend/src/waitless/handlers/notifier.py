"""DynamoDB Stream handler sending idempotent turn notifications via Amazon SES."""

from __future__ import annotations

import html
import logging
import os
from dataclasses import dataclass
from typing import Any, Protocol

from waitless.common.logging import trace_lambda
from waitless.common.wiring import get_repository
from waitless.domain.models import Token, TokenStatus
from waitless.domain.service import ordered_waiting_tokens
from waitless.repositories.base import QueueRepository

logger = logging.getLogger(__name__)

DEFAULT_NEAR_THRESHOLD = 3


@dataclass(frozen=True, slots=True)
class EmailMessage:
    """Rendered transactional notification email (plain text + minimal HTML)."""

    subject: str
    text_body: str
    html_body: str


class EmailSender(Protocol):
    """Port for sending a rendered notification email."""

    def send_email(self, *, to_address: str, message: EmailMessage) -> None:
        """Deliver the email or raise on transport error."""


class SesEmailSender:
    """Amazon SES v1 transactional email sender."""

    def __init__(self, sender_email: str, ses_client: Any | None = None) -> None:
        self._sender_email = sender_email
        self._client = ses_client

    def _get_client(self) -> Any:
        if self._client is None:
            import boto3

            self._client = boto3.client("ses")
        return self._client

    def send_email(self, *, to_address: str, message: EmailMessage) -> None:
        self._get_client().send_email(
            Source=self._sender_email,
            Destination={"ToAddresses": [to_address]},
            Message={
                "Subject": {"Data": message.subject, "Charset": "UTF-8"},
                "Body": {
                    "Text": {"Data": message.text_body, "Charset": "UTF-8"},
                    "Html": {"Data": message.html_body, "Charset": "UTF-8"},
                },
            },
        )


def _token_url(frontend_url: str, token_id: str) -> str:
    base = frontend_url.rstrip("/")
    return f"{base}/t/{token_id}" if base else f"/t/{token_id}"


def render_called_email(
    *,
    queue_name: str,
    display_code: str,
    token_id: str,
    frontend_url: str,
) -> EmailMessage:
    """Render the 'It's your turn' email (no tracking pixels)."""
    link = _token_url(frontend_url, token_id)
    subject = f"It's your turn at {queue_name} ({display_code})"
    text_body = (
        f"Hello,\n\n"
        f"Token {display_code} has been called at {queue_name}. "
        f"Please proceed to the counter now.\n\n"
        f"View your ticket: {link}\n"
    )
    html_body = (
        "<div style=\"font-family:sans-serif;max-width:480px;line-height:1.5\">"
        f"<h2>It's your turn: {html.escape(display_code)}</h2>"
        f"<p>Your token at <strong>{html.escape(queue_name)}</strong> has been called. "
        "Please proceed to the counter now.</p>"
        f"<p><a href=\"{html.escape(link)}\">Open your live ticket</a></p>"
        "</div>"
    )
    return EmailMessage(subject=subject, text_body=text_body, html_body=html_body)


def render_near_turn_email(
    *,
    queue_name: str,
    display_code: str,
    people_ahead: int,
    token_id: str,
    frontend_url: str,
) -> EmailMessage:
    """Render the 'Almost your turn' email (no tracking pixels)."""
    link = _token_url(frontend_url, token_id)
    ahead_text = (
        "You're next in line"
        if people_ahead == 0
        else f"{people_ahead} {'person' if people_ahead == 1 else 'people'} ahead of you"
    )
    subject = f"Almost your turn at {queue_name} ({display_code})"
    text_body = (
        f"Hello,\n\n"
        f"Heads up for token {display_code} at {queue_name}: {ahead_text}.\n\n"
        f"Track live status: {link}\n"
    )
    html_body = (
        "<div style=\"font-family:sans-serif;max-width:480px;line-height:1.5\">"
        f"<h2>Almost your turn: {html.escape(display_code)}</h2>"
        f"<p>{html.escape(ahead_text)} at <strong>{html.escape(queue_name)}</strong>.</p>"
        f"<p><a href=\"{html.escape(link)}\">Track your live ticket</a></p>"
        "</div>"
    )
    return EmailMessage(subject=subject, text_body=text_body, html_body=html_body)


def _deserialize_av(value: Any) -> Any:
    """Convert DynamoDB AttributeValue payloads into plain Python objects."""
    if not isinstance(value, dict) or len(value) != 1:
        return value
    tag, inner = next(iter(value.items()))
    if tag == "S":
        return str(inner)
    if tag == "N":
        return int(inner) if "." not in str(inner) else float(inner)
    if tag == "BOOL":
        return bool(inner)
    if tag == "NULL":
        return None
    if tag == "M" and isinstance(inner, dict):
        return {k: _deserialize_av(v) for k, v in inner.items()}
    if tag == "L" and isinstance(inner, list):
        return [_deserialize_av(item) for item in inner]
    return value


def _deserialize_image(image: dict[str, Any] | None) -> dict[str, Any]:
    if not image:
        return {}
    return {k: _deserialize_av(v) for k, v in image.items()}


def _send_safely(
    sender: EmailSender,
    *,
    to_address: str,
    message: EmailMessage,
    token_id: str,
) -> bool:
    try:
        sender.send_email(to_address=to_address, message=message)
        return True
    except Exception:
        logger.exception("Failed sending notification email for token %s", token_id)
        return False


def _queue_display_name(repo: QueueRepository, queue_id: str) -> str:
    queue = repo.get_queue(queue_id)
    return queue.name if queue is not None else "your queue"


def _maybe_notify_called(
    *,
    new_img: dict[str, Any],
    old_img: dict[str, Any],
    repo: QueueRepository,
    sender: EmailSender,
    frontend_url: str,
) -> int:
    if new_img.get("status") != TokenStatus.CALLED.value:
        return 0
    if old_img.get("status") == TokenStatus.CALLED.value:
        return 0
    token_id = new_img.get("tokenId")
    email = new_img.get("visitorEmail")
    if not token_id or not email or new_img.get("notifiedCalled"):
        return 0
    if not repo.try_claim_notification(str(token_id), "called"):
        return 0
    queue_name = _queue_display_name(repo, str(new_img.get("queueId", "")))
    msg = render_called_email(
        queue_name=queue_name,
        display_code=str(new_img.get("displayCode", "")),
        token_id=str(token_id),
        frontend_url=frontend_url,
    )
    sent = _send_safely(
        sender,
        to_address=str(email),
        message=msg,
        token_id=str(token_id),
    )
    return 1 if sent else 0


def _notify_near_tokens_for_day(
    *,
    queue_id: str,
    queue_date: str,
    repo: QueueRepository,
    sender: EmailSender,
    near_threshold: int,
    frontend_url: str,
) -> int:
    tokens: list[Token] = repo.list_tokens(queue_id, queue_date)
    waiting = ordered_waiting_tokens(tokens)
    sent = 0
    queue_name: str | None = None
    for idx, token in enumerate(waiting):
        people_ahead = idx
        if people_ahead > near_threshold:
            break
        if not token.visitor_email or token.notified_near:
            continue
        if not repo.try_claim_notification(token.token_id, "near"):
            continue
        if queue_name is None:
            queue_name = _queue_display_name(repo, queue_id)
        msg = render_near_turn_email(
            queue_name=queue_name,
            display_code=token.display_code,
            people_ahead=people_ahead,
            token_id=token.token_id,
            frontend_url=frontend_url,
        )
        if _send_safely(
            sender,
            to_address=token.visitor_email,
            message=msg,
            token_id=token.token_id,
        ):
            sent += 1
    return sent


def process_stream_event(
    event: dict[str, Any],
    *,
    repo: QueueRepository,
    sender: EmailSender,
    near_threshold: int = DEFAULT_NEAR_THRESHOLD,
    frontend_url: str = "",
) -> int:
    """Process a DynamoDB Stream batch and return number of emails delivered."""
    records = event.get("Records", [])
    sent = 0
    affected_days: set[tuple[str, str]] = set()

    for record in records:
        event_name = record.get("eventName")
        if event_name not in {"INSERT", "MODIFY"}:
            continue
        ddb = record.get("dynamodb", {})
        new_img = _deserialize_image(ddb.get("NewImage"))
        old_img = _deserialize_image(ddb.get("OldImage"))
        if not new_img:
            continue

        sent += _maybe_notify_called(
            new_img=new_img,
            old_img=old_img,
            repo=repo,
            sender=sender,
            frontend_url=frontend_url,
        )
        queue_id = new_img.get("queueId")
        queue_date = new_img.get("queueDate")
        if queue_id and queue_date:
            affected_days.add((str(queue_id), str(queue_date)))

    for queue_id, queue_date in sorted(affected_days):
        sent += _notify_near_tokens_for_day(
            queue_id=queue_id,
            queue_date=queue_date,
            repo=repo,
            sender=sender,
            near_threshold=near_threshold,
            frontend_url=frontend_url,
        )

    return sent


def lambda_handler(event: dict[str, Any], context: Any = None) -> dict[str, int]:
    """AWS Lambda entrypoint for DynamoDB Streams email notifications."""
    with trace_lambda(route="stream:tokens", context=context):
        sender_email = os.environ.get("WAITLESS_SENDER_EMAIL", "").strip()
        if not sender_email:
            logger.warning("WAITLESS_SENDER_EMAIL is not configured; skipping notifications")
            return {"sent": 0}
        frontend_url = os.environ.get("FRONTEND_APP_URL", "").strip()
        repo = get_repository()
        sender = SesEmailSender(sender_email=sender_email)
        sent = process_stream_event(
            event,
            repo=repo,
            sender=sender,
            frontend_url=frontend_url,
        )
        return {"sent": sent}
