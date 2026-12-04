# WaitLess Operations Runbook

## 1. CloudWatch Logs Insights Queries
Select the relevant `/aws/lambda/waitless-*` log group(s) in CloudWatch Logs Insights. Because every Lambda emits single-line JSON (`request_id`, `route`, `status`, `duration_ms`, `queue_id`), fields auto-parse cleanly.

### Errors in the last hour
```sql
fields @timestamp, request_id, route, status, error_code, queue_id
| filter status >= 500 or ispresent(error_code)
| sort @timestamp desc
| limit 50
```

### Slowest requests (latency tail check)
```sql
fields @timestamp, route, status, duration_ms, queue_id, request_id
| filter event = "request_end" or event = "lambda_end"
| sort duration_ms desc
| limit 25
```

### Top routes by call volume & p95 latency
```sql
fields route, duration_ms
| filter event = "request_end"
| stats count() as requests, avg(duration_ms) as avg_ms, pct(duration_ms, 95) as p95_ms by route
| sort requests desc
```

---

## 2. CloudWatch Alarms & Incident Playbook
*(Alarms are wired to the WaitLess CloudWatch Dashboard and SNS email topic; live email confirmation awaits AWS sign-in per ADR 004.)*

### Alarm: `LambdaErrorsAlarm` (`PublicApiFunction`, `StaffApiFunction`, `RealtimeFunction`)
- **What it means:** At least one unhandled 5xx crash occurred in a core Lambda function over 5 minutes.
- **What to do first:** Run the **"Errors in the last hour"** Logs Insights query above, note the `request_id` and `route`, and inspect the preceding deployment diff (`git log -n 5`).

### Alarm: `HttpApi5xxAlarm` (`AWS::ApiGateway::HttpApi` `5xx`)
- **What it means:** API Gateway returned 5xx gateway errors to visitors or staff (timeout >10s, Lambda crash, or integration failure).
- **What to do first:** Check DynamoDB throttling and Lambda duration/error widgets on the CloudWatch Dashboard; if caused by a bad deploy, roll back to the previous git tag (`git checkout phase-X-complete`) and re-run deploy.

### Alarm: `DynamoDBThrottledAlarm` (`TokensTable` / `QueuesTable` throttles)
- **What it means:** Read/write requests exceeded provisioned or rapid-burst limits on DynamoDB.
- **What to do first:** Verify all tables use `PAY_PER_REQUEST`, check for runaway retry loops or abusive traffic on `POST /queues/{queueId}/tokens`, and tighten API stage/route throttling if needed.

### Alarm: `SweeperMissedScheduleAlarm` (`SweeperFunction` invocations < 1 over 10 min)
- **What it means:** The auto no-show sweeper (`rate(1 minute)`) failed to run for 10 consecutive minutes, so abandoned `CALLED` tokens are not auto-skipping.
- **What to do first:** Verify EventBridge `ScheduleV2` state in AWS Console, inspect `/aws/lambda/waitless-sweeper-*` logs for IAM/runtime errors, and manually invoke a sweep if needed.

### Alarm: `NotifierFailureAlarm` (`NotifierFunction` errors or `NotifierDeadLetterQueue` visible messages)
- **What it means:** Stream-triggered SES email delivery failed repeatedly and landed in the SQS dead-letter queue (`waitless-notifier-dlq`).
- **What to do first:** Check `/aws/lambda/waitless-notifier-*` logs (common cause: SES sandbox blocking an unverified recipient email) and inspect/redrive messages in `NotifierDeadLetterQueue` after fixing.
