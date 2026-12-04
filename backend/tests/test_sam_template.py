import json
from pathlib import Path
from typing import Any

import yaml


class _CfnLoader(yaml.SafeLoader):
    """YAML loader accepting CloudFormation intrinsic tags (!Ref, !Sub, !GetAtt)."""


def _cfn_tag(loader: yaml.SafeLoader, tag_suffix: str, node: yaml.Node) -> dict[str, Any]:
    if isinstance(node, yaml.ScalarNode):
        return {tag_suffix: loader.construct_scalar(node)}
    if isinstance(node, yaml.SequenceNode):
        return {tag_suffix: loader.construct_sequence(node)}
    return {tag_suffix: loader.construct_mapping(node)}


_CfnLoader.add_multi_constructor("!", _cfn_tag)


def _load_template() -> dict[str, Any]:
    template_path = Path(__file__).resolve().parents[2] / "infra" / "template.yaml"
    return yaml.load(template_path.read_text(encoding="utf-8"), Loader=_CfnLoader)


def test_sam_template_dynamodb_tables_are_on_demand_with_expected_gsis() -> None:
    tpl = _load_template()
    resources = tpl["Resources"]

    for name in ("QueuesTable", "TokensTable", "CountersTable"):
        table = resources[name]
        assert table["Properties"]["BillingMode"] == "PAY_PER_REQUEST"
        assert table["DeletionPolicy"] == "Retain"

    queues_gsi = resources["QueuesTable"]["Properties"]["GlobalSecondaryIndexes"][0]
    tokens_gsi = resources["TokensTable"]["Properties"]["GlobalSecondaryIndexes"][0]
    assert queues_gsi["IndexName"] == "owner-index"
    assert tokens_gsi["IndexName"] == "tokenId-index"
    assert resources["TokensTable"]["Properties"]["TimeToLiveSpecification"]["Enabled"] is True
    assert resources["CountersTable"]["Properties"]["TimeToLiveSpecification"]["Enabled"] is True


def test_sam_template_routes_and_cognito_auth_enforcement() -> None:
    tpl = _load_template()
    resources = tpl["Resources"]

    assert (
        resources["StaffUserPool"]["Properties"]["AdminCreateUserConfig"][
            "AllowAdminCreateUserOnly"
        ]
        is True
    )

    public_events = resources["PublicApiFunction"]["Properties"]["Events"]
    assert len(public_events) == 4
    for event in public_events.values():
        assert "Auth" not in event["Properties"]

    staff_events = resources["StaffApiFunction"]["Properties"]["Events"]
    assert len(staff_events) == 11
    assert "GetQueueAnalytics" in staff_events
    for event in staff_events.values():
        assert event["Properties"]["Auth"]["Authorizer"] == "CognitoJwt"


def test_sam_template_private_s3_and_cloudfront_spa_fallback() -> None:
    tpl = _load_template()
    resources = tpl["Resources"]

    pab = resources["FrontendBucket"]["Properties"]["PublicAccessBlockConfiguration"]
    assert pab == {
        "BlockPublicAcls": True,
        "BlockPublicPolicy": True,
        "IgnorePublicAcls": True,
        "RestrictPublicBuckets": True,
    }

    dist_cfg = resources["FrontendDistribution"]["Properties"]["DistributionConfig"]
    assert dist_cfg["DefaultRootObject"] == "index.html"
    error_codes = {item["ErrorCode"]: item for item in dist_cfg["CustomErrorResponses"]}
    assert error_codes[403]["ResponsePagePath"] == "/index.html"
    assert error_codes[404]["ResponsePagePath"] == "/index.html"


def test_sam_template_defines_websocket_api_and_connections_table() -> None:
    tpl = _load_template()
    resources = tpl["Resources"]

    conn_table = resources["ConnectionsTable"]["Properties"]
    assert conn_table["BillingMode"] == "PAY_PER_REQUEST"
    assert conn_table["GlobalSecondaryIndexes"][0]["IndexName"] == "queue-index"
    assert conn_table["TimeToLiveSpecification"]["Enabled"] is True

    ws_api = resources["WaitLessWebSocketApi"]["Properties"]
    assert ws_api["ProtocolType"] == "WEBSOCKET"

    route_keys = {
        res["Properties"]["RouteKey"]
        for res in resources.values()
        if res.get("Type") == "AWS::ApiGatewayV2::Route"
    }
    assert route_keys == {"$connect", "$disconnect", "subscribe", "ping", "$default"}
    assert "WebSocketUrl" in tpl["Outputs"]

    for fn_name in ("PublicApiFunction", "StaffApiFunction"):
        fn_props = resources[fn_name]["Properties"]
        assert "WAITLESS_WS_ENDPOINT" in fn_props["Environment"]["Variables"]
        actions = [
            action
            for policy in fn_props["Policies"]
            if isinstance(policy, dict) and "Statement" in policy
            for action in policy["Statement"]["Action"]
        ]
        assert "execute-api:ManageConnections" in actions

    realtime_policies = resources["RealtimeFunction"]["Properties"]["Policies"]
    assert all("Statement" not in p for p in realtime_policies)


def test_sam_template_defines_token_stream_and_notifier_with_ses_permissions() -> None:
    tpl = _load_template()
    resources = tpl["Resources"]

    tokens_props = resources["TokensTable"]["Properties"]
    assert tokens_props["StreamSpecification"] == {"StreamViewType": "NEW_AND_OLD_IMAGES"}
    assert "NotifierDeadLetterQueue" in resources

    notifier = resources["NotifierFunction"]["Properties"]
    assert notifier["Handler"] == "waitless.handlers.notifier.lambda_handler"
    ses_actions = [
        action
        for policy in notifier["Policies"]
        if isinstance(policy, dict) and "Statement" in policy
        for action in policy["Statement"]["Action"]
    ]
    assert ses_actions == ["ses:SendEmail"]

    stream_event = notifier["Events"]["TokenStream"]["Properties"]
    assert stream_event["StartingPosition"] == "LATEST"
    assert stream_event["MaximumRetryAttempts"] == 2
    assert "DestinationConfig" in stream_event


def test_sam_template_defines_eventbridge_sweeper_and_queue_status_gsi() -> None:
    tpl = _load_template()
    resources = tpl["Resources"]

    queues_gsis = {
        idx["IndexName"]
        for idx in resources["QueuesTable"]["Properties"]["GlobalSecondaryIndexes"]
    }
    assert {"owner-index", "status-index"}.issubset(queues_gsis)

    sweeper = resources["SweeperFunction"]["Properties"]
    assert sweeper["Handler"] == "waitless.handlers.sweeper.lambda_handler"
    schedule_event = sweeper["Events"]["NoShowSweepSchedule"]
    assert schedule_event["Type"] == "ScheduleV2"
    assert schedule_event["Properties"]["ScheduleExpression"] == "rate(1 minute)"


def test_sam_template_sets_14_day_log_retention_and_distribution_output() -> None:
    tpl = _load_template()
    resources = tpl["Resources"]

    log_groups = [
        res for res in resources.values() if res.get("Type") == "AWS::Logs::LogGroup"
    ]
    assert len(log_groups) == 5
    for lg in log_groups:
        assert lg["Properties"]["RetentionInDays"] == 14

    assert "FrontendDistributionId" in tpl["Outputs"]


def test_sam_template_defines_cloudwatch_dashboard_and_sns_alarms() -> None:
    tpl = _load_template()
    resources = tpl["Resources"]

    assert resources["AlertsTopic"]["Type"] == "AWS::SNS::Topic"
    assert resources["AlertsEmailSubscription"]["Condition"] == "HasAlarmEmail"

    dash_body = resources["WaitLessDashboard"]["Properties"]["DashboardBody"]["Sub"]
    parsed_dash = json.loads(dash_body)
    assert len(parsed_dash["widgets"]) == 4

    alarms = {
        name: res["Properties"]
        for name, res in resources.items()
        if res.get("Type") == "AWS::CloudWatch::Alarm"
    }
    assert set(alarms) == {
        "PublicApiErrorsAlarm",
        "HttpApi5xxAlarm",
        "DynamoDBThrottleAlarm",
        "SweeperMissedScheduleAlarm",
        "NotifierDlqAlarm",
    }
    for alarm in alarms.values():
        assert alarm["AlarmActions"] == [{"Ref": "AlertsTopic"}]
    assert alarms["SweeperMissedScheduleAlarm"]["TreatMissingData"] == "breaching"


def test_sam_template_hardening_throttling_headers_and_pitr() -> None:
    tpl = _load_template()
    resources = tpl["Resources"]

    queues_pitr = resources["QueuesTable"]["Properties"]["PointInTimeRecoverySpecification"]
    assert queues_pitr["PointInTimeRecoveryEnabled"] is True

    http_api = resources["WaitLessHttpApi"]["Properties"]
    join_throttle = http_api["RouteSettings"]["POST /queues/{queueId}/tokens"]
    default_rate = http_api["DefaultRouteSettings"]["ThrottlingRateLimit"]
    assert join_throttle["ThrottlingRateLimit"] < default_rate

    headers_cfg = resources["FrontendSecurityHeadersPolicy"]["Properties"][
        "ResponseHeadersPolicyConfig"
    ]["SecurityHeadersConfig"]
    assert headers_cfg["StrictTransportSecurity"]["AccessControlMaxAgeSec"] == 31536000
    assert headers_cfg["ContentTypeOptions"]["Override"] is True
    assert headers_cfg["FrameOptions"]["FrameOption"] == "DENY"
    assert headers_cfg["ReferrerPolicy"]["ReferrerPolicy"] == "strict-origin-when-cross-origin"
    assert "frame-ancestors 'none'" in headers_cfg["ContentSecurityPolicy"]["ContentSecurityPolicy"]

    cache_cfg = resources["FrontendDistribution"]["Properties"]["DistributionConfig"][
        "DefaultCacheBehavior"
    ]
    assert cache_cfg["ResponseHeadersPolicyId"] == {"Ref": "FrontendSecurityHeadersPolicy"}
