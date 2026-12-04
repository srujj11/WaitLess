from datetime import UTC, datetime

import boto3
import pytest
from moto import mock_aws
from repository_contract import RepositoryContractTests

from waitless.common.clock import FakeClock
from waitless.domain.errors import ConflictError
from waitless.domain.models import QueueStatus
from waitless.domain.service import QueueService
from waitless.repositories.dynamodb import DynamoRepository


def _create_waitless_tables(dynamodb_resource) -> None:
    dynamodb_resource.create_table(
        TableName="waitless-queues",
        KeySchema=[{"AttributeName": "queueId", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "queueId", "AttributeType": "S"},
            {"AttributeName": "ownerId", "AttributeType": "S"},
            {"AttributeName": "createdAt", "AttributeType": "S"},
            {"AttributeName": "status", "AttributeType": "S"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "owner-index",
                "KeySchema": [
                    {"AttributeName": "ownerId", "KeyType": "HASH"},
                    {"AttributeName": "createdAt", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
            {
                "IndexName": "status-index",
                "KeySchema": [
                    {"AttributeName": "status", "KeyType": "HASH"},
                    {"AttributeName": "queueId", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    dynamodb_resource.create_table(
        TableName="waitless-tokens",
        KeySchema=[
            {"AttributeName": "queueDay", "KeyType": "HASH"},
            {"AttributeName": "number", "KeyType": "RANGE"},
        ],
        AttributeDefinitions=[
            {"AttributeName": "queueDay", "AttributeType": "S"},
            {"AttributeName": "number", "AttributeType": "N"},
            {"AttributeName": "tokenId", "AttributeType": "S"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "tokenId-index",
                "KeySchema": [{"AttributeName": "tokenId", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    dynamodb_resource.create_table(
        TableName="waitless-counters",
        KeySchema=[{"AttributeName": "counterKey", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "counterKey", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )


class TestDynamoRepository(RepositoryContractTests):
    @pytest.fixture(autouse=True)
    def _aws_env(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
        monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
        monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
        with mock_aws():
            resource = boto3.resource("dynamodb", region_name="ap-south-1")
            _create_waitless_tables(resource)
            self._resource = resource
            yield

    def make_repo(self) -> DynamoRepository:
        return DynamoRepository(dynamodb_resource=self._resource)

    def test_conditional_writes_prevent_double_calling_in_service(self) -> None:
        repo = self.make_repo()
        clock = FakeClock(datetime(2026, 12, 2, 5, 0, tzinfo=UTC))
        service = QueueService(repo, clock)

        q = service.create_queue("staff-1", "Dr. Rao", "City Clinic", prefix="A")
        joined = service.join_queue(q.queue_id, "Asha")

        # Simulate two staff sessions reading the same WAITING token snapshot before either writes
        stale_snapshot = repo.get_token(joined.token.token_id)
        assert stale_snapshot is not None

        called = service.call_next(q.queue_id, "staff-1")
        assert called is not None

        # A second conditional write expecting WAITING must fail with ConflictError
        stale_snapshot.status = called.status
        with pytest.raises(ConflictError):
            from waitless.domain.models import TokenStatus

            repo.save_token(stale_snapshot, expected_status=TokenStatus.WAITING)

    def test_decimal_fields_round_trip_as_python_ints(self) -> None:
        repo = self.make_repo()
        clock = FakeClock(datetime(2026, 12, 2, 5, 0, tzinfo=UTC))
        service = QueueService(repo, clock)

        q = service.create_queue(
            "staff-1",
            "Dr. Rao",
            "City Clinic",
            default_service_minutes=7,
            max_waiting=45,
            grace_minutes=6,
        )
        loaded_q = repo.get_queue(q.queue_id)
        assert loaded_q is not None
        assert type(loaded_q.default_service_minutes) is int
        assert type(loaded_q.max_waiting) is int
        assert type(loaded_q.grace_minutes) is int

        token = service.join_queue(q.queue_id, "Asha").token
        loaded_t = repo.get_token(token.token_id)
        assert loaded_t is not None
        assert type(loaded_t.number) is int

        assert repo.try_claim_notification(token.token_id, "near") is True
        assert repo.try_claim_notification(token.token_id, "near") is False
        assert repo.try_claim_notification(token.token_id, "called") is True
        assert repo.try_claim_notification(token.token_id, "called") is False
        assert [item.queue_id for item in repo.list_queues_by_status(QueueStatus.OPEN)] == [
            q.queue_id
        ]
        raw_item = repo._tokens.get_item(
            Key={"queueDay": f"{q.queue_id}#{token.queue_date}", "number": token.number}
        )["Item"]
        assert int(raw_item["ttl"]) == int(token.created_at.timestamp()) + (30 * 24 * 60 * 60)
