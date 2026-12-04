import boto3
import pytest
from moto import mock_aws

from waitless.repositories.connections import (
    ConnectionRepository,
    DynamoConnectionRepository,
    InMemoryConnectionRepository,
)


def _exercise_connection_repo(repo: ConnectionRepository) -> None:
    repo.add_connection("conn-1", "q-1", token_id="tok-1", ttl=1900000000)
    repo.add_connection("conn-2", "q-1", ttl=1900000000)
    repo.add_connection("conn-3", "q-2", ttl=1900000000)

    q1_conns = repo.list_connections_for_queue("q-1")
    assert {c.connection_id for c in q1_conns} == {"conn-1", "conn-2"}
    tok_conn = next(c for c in q1_conns if c.connection_id == "conn-1")
    assert tok_conn.token_id == "tok-1"

    repo.remove_connection("conn-1")
    assert {c.connection_id for c in repo.list_connections_for_queue("q-1")} == {
        "conn-2"
    }
    # Removing non-existent connection is a no-op
    repo.remove_connection("missing")


def test_in_memory_connection_repository() -> None:
    _exercise_connection_repo(InMemoryConnectionRepository())


def test_dynamo_connection_repository_with_moto(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")

    with mock_aws():
        resource = boto3.resource("dynamodb", region_name="ap-south-1")
        resource.create_table(
            TableName="waitless-connections",
            KeySchema=[{"AttributeName": "connectionId", "KeyType": "HASH"}],
            AttributeDefinitions=[
                {"AttributeName": "connectionId", "AttributeType": "S"},
                {"AttributeName": "queueId", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "queue-index",
                    "KeySchema": [{"AttributeName": "queueId", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        repo = DynamoConnectionRepository(dynamodb_resource=resource)
        _exercise_connection_repo(repo)
