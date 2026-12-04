"""DynamoDB implementation of QueueRepository using boto3."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Literal

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from waitless.domain.errors import ConflictError
from waitless.domain.models import Queue, QueueStatus, Token, TokenStatus
from waitless.repositories.base import QueueRepository

TOKEN_TTL_SECONDS = 30 * 24 * 60 * 60


def _to_int(value: int | Decimal) -> int:
    return int(value)


def _dt_to_iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat()


def _iso_to_dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _queue_day(queue_id: str, queue_date: str) -> str:
    return f"{queue_id}#{queue_date}"


class DynamoRepository(QueueRepository):
    """DynamoDB-backed QueueRepository using three purpose-built tables."""

    def __init__(
        self,
        *,
        queues_table_name: str | None = None,
        tokens_table_name: str | None = None,
        counters_table_name: str | None = None,
        dynamodb_resource: Any = None,
    ) -> None:
        resource = dynamodb_resource or boto3.resource("dynamodb")
        self._queues = resource.Table(
            queues_table_name or os.environ.get("WAITLESS_QUEUES_TABLE", "waitless-queues")
        )
        self._tokens = resource.Table(
            tokens_table_name or os.environ.get("WAITLESS_TOKENS_TABLE", "waitless-tokens")
        )
        self._counters = resource.Table(
            counters_table_name
            or os.environ.get("WAITLESS_COUNTERS_TABLE", "waitless-counters")
        )

    @staticmethod
    def _queue_to_item(queue: Queue) -> dict[str, Any]:
        return {
            "queueId": queue.queue_id,
            "ownerId": queue.owner_id,
            "name": queue.name,
            "orgName": queue.org_name,
            "prefix": queue.prefix,
            "status": queue.status.value,
            "timezone": queue.timezone,
            "defaultServiceMinutes": queue.default_service_minutes,
            "maxWaiting": queue.max_waiting,
            "graceMinutes": queue.grace_minutes,
            "createdAt": _dt_to_iso(queue.created_at),
        }

    @staticmethod
    def _item_to_queue(item: dict[str, Any]) -> Queue:
        return Queue(
            queue_id=item["queueId"],
            owner_id=item["ownerId"],
            name=item["name"],
            org_name=item["orgName"],
            prefix=item["prefix"],
            status=QueueStatus(item["status"]),
            timezone=item["timezone"],
            default_service_minutes=_to_int(item["defaultServiceMinutes"]),
            max_waiting=_to_int(item["maxWaiting"]),
            grace_minutes=_to_int(item["graceMinutes"]),
            created_at=_iso_to_dt(item["createdAt"]),
        )

    @staticmethod
    def _token_to_item(token: Token) -> dict[str, Any]:
        item: dict[str, Any] = {
            "queueDay": _queue_day(token.queue_id, token.queue_date),
            "number": token.number,
            "tokenId": token.token_id,
            "queueId": token.queue_id,
            "queueDate": token.queue_date,
            "displayCode": token.display_code,
            "visitorName": token.visitor_name,
            "isPriority": token.is_priority,
            "status": token.status.value,
            "notifiedNear": token.notified_near,
            "notifiedCalled": token.notified_called,
            "createdAt": _dt_to_iso(token.created_at),
            "ttl": int(token.created_at.timestamp()) + TOKEN_TTL_SECONDS,
        }
        if token.visitor_email is not None:
            item["visitorEmail"] = token.visitor_email
        if token.called_at is not None:
            item["calledAt"] = _dt_to_iso(token.called_at)
        if token.started_at is not None:
            item["startedAt"] = _dt_to_iso(token.started_at)
        if token.completed_at is not None:
            item["completedAt"] = _dt_to_iso(token.completed_at)
        return item

    @staticmethod
    def _item_to_token(item: dict[str, Any]) -> Token:
        return Token(
            token_id=item["tokenId"],
            queue_id=item["queueId"],
            queue_date=item["queueDate"],
            number=_to_int(item["number"]),
            display_code=item["displayCode"],
            visitor_name=item["visitorName"],
            visitor_email=item.get("visitorEmail"),
            is_priority=bool(item.get("isPriority", False)),
            status=TokenStatus(item["status"]),
            created_at=_iso_to_dt(item["createdAt"]),
            called_at=_iso_to_dt(item["calledAt"]) if "calledAt" in item else None,
            started_at=_iso_to_dt(item["startedAt"]) if "startedAt" in item else None,
            completed_at=(
                _iso_to_dt(item["completedAt"]) if "completedAt" in item else None
            ),
            notified_near=bool(item.get("notifiedNear", False)),
            notified_called=bool(item.get("notifiedCalled", False)),
        )

    def save_queue(self, queue: Queue) -> None:
        self._queues.put_item(Item=self._queue_to_item(queue))

    def get_queue(self, queue_id: str) -> Queue | None:
        resp = self._queues.get_item(Key={"queueId": queue_id})
        item = resp.get("Item")
        return self._item_to_queue(item) if item is not None else None

    def _query_queues(self, index_name: str, key_expr: Any) -> list[Queue]:
        items: list[dict[str, Any]] = []
        kwargs: dict[str, Any] = {
            "IndexName": index_name,
            "KeyConditionExpression": key_expr,
        }
        while True:
            resp = self._queues.query(**kwargs)
            items.extend(resp.get("Items", []))
            last_key = resp.get("LastEvaluatedKey")
            if not last_key:
                break
            kwargs["ExclusiveStartKey"] = last_key
        queues = [self._item_to_queue(item) for item in items]
        return sorted(queues, key=lambda q: (q.created_at, q.queue_id))

    def list_queues_by_owner(self, owner_id: str) -> list[Queue]:
        return self._query_queues("owner-index", Key("ownerId").eq(owner_id))

    def list_queues_by_status(self, status: QueueStatus) -> list[Queue]:
        return self._query_queues("status-index", Key("status").eq(status.value))

    def next_token_number(self, queue_id: str, queue_date: str) -> int:
        resp = self._counters.update_item(
            Key={"counterKey": _queue_day(queue_id, queue_date)},
            UpdateExpression="ADD lastNumber :one",
            ExpressionAttributeValues={":one": 1},
            ReturnValues="UPDATED_NEW",
        )
        return _to_int(resp["Attributes"]["lastNumber"])

    def save_token(
        self,
        token: Token,
        expected_status: TokenStatus | None = None,
    ) -> None:
        item = self._token_to_item(token)
        if expected_status is None:
            self._tokens.put_item(Item=item)
            return
        try:
            self._tokens.put_item(
                Item=item,
                ConditionExpression="attribute_exists(queueDay) AND #st = :expected",
                ExpressionAttributeNames={"#st": "status"},
                ExpressionAttributeValues={":expected": expected_status.value},
            )
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")
            if error_code == "ConditionalCheckFailedException":
                raise ConflictError(
                    f"Token {token.token_id} was modified concurrently"
                ) from exc
            raise

    def get_token(self, token_id: str) -> Token | None:
        resp = self._tokens.query(
            IndexName="tokenId-index",
            KeyConditionExpression=Key("tokenId").eq(token_id),
            Limit=1,
        )
        items = resp.get("Items", [])
        return self._item_to_token(items[0]) if items else None

    def list_tokens(self, queue_id: str, queue_date: str) -> list[Token]:
        items: list[dict[str, Any]] = []
        kwargs: dict[str, Any] = {
            "KeyConditionExpression": Key("queueDay").eq(
                _queue_day(queue_id, queue_date)
            ),
            "ScanIndexForward": True,
        }
        while True:
            resp = self._tokens.query(**kwargs)
            items.extend(resp.get("Items", []))
            last_key = resp.get("LastEvaluatedKey")
            if not last_key:
                break
            kwargs["ExclusiveStartKey"] = last_key
        return [self._item_to_token(item) for item in items]

    def get_idempotent_token_id(self, queue_id: str, idempotency_key: str) -> str | None:
        resp = self._counters.get_item(
            Key={"counterKey": f"IDEM#{queue_id}#{idempotency_key}"}
        )
        item = resp.get("Item")
        return str(item["tokenId"]) if item and "tokenId" in item else None

    def save_idempotent_token_id(
        self,
        queue_id: str,
        idempotency_key: str,
        token_id: str,
        expires_at_epoch: int,
    ) -> None:
        try:
            self._counters.put_item(
                Item={
                    "counterKey": f"IDEM#{queue_id}#{idempotency_key}",
                    "tokenId": token_id,
                    "ttl": int(expires_at_epoch),
                },
                ConditionExpression="attribute_not_exists(counterKey)",
            )
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")
            if error_code != "ConditionalCheckFailedException":
                raise

    def try_claim_notification(
        self,
        token_id: str,
        kind: Literal["near", "called"],
    ) -> bool:
        token = self.get_token(token_id)
        if token is None:
            return False
        attr_name = "notifiedNear" if kind == "near" else "notifiedCalled"
        try:
            self._tokens.update_item(
                Key={
                    "queueDay": _queue_day(token.queue_id, token.queue_date),
                    "number": token.number,
                },
                UpdateExpression="SET #flag = :true",
                ConditionExpression="attribute_not_exists(#flag) OR #flag = :false",
                ExpressionAttributeNames={"#flag": attr_name},
                ExpressionAttributeValues={":true": True, ":false": False},
            )
            return True
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")
            if error_code == "ConditionalCheckFailedException":
                return False
            raise
