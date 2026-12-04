# WaitLess Service Level Objectives (Targets) & Reliability Notes

> **Important (`ADR 004`):** These metrics are **design SLO targets**, **not** live production SLA claims. Actual baseline measurement awaits AWS deployment (`sam deploy`).

## 1. SLO Targets
| Service Area | Target | How It Is Measured |
| --- | --- | --- |
| **Visitor Join Availability** | **>= 99.5%** successful `POST /queues/{queueId}/tokens` responses (excluding client `4xx` validation errors) | HTTP API Gateway `5xx` divided by total `POST /queues/{queueId}/tokens` requests in CloudWatch Metrics / Logs Insights (`duration`, `status`) |
| **API Latency & Live Fan-Out Speed** | **p95 HTTP latency <= 500 ms**; **p95 WebSocket push delivery <= 2,000 ms** | API Gateway `Latency` `p95` metric in `WaitLessDashboard` + `scripts/realtime_load_test.py` against deployed endpoints |
| **No-Show Sweeper Freshness** | **<= 2 minutes** delay past `grace_minutes` | `SweeperMissedScheduleAlarm` checks `Invocations >= 1` per 10-minute window (`TreatMissingData: breaching`) |

## 2. Backup & Retry Design (Reliability)
- **DynamoDB Point-in-Time Recovery (PITR):** Enabled on `QueuesTable` (`infra/template.yaml`) for continuous 35-day second-level restore of queue configuration against accidental edits/deletes. Kept disabled on ephemeral `TokensTable` and `CountersTable` (30-day TTL items) to minimize storage overhead.
- **Deliberate Lambda Timeout & Retry Behavior:**
  - **HTTP/REST & WebSocket Lambdas (`PublicApiFunction`, `StaffApiFunction`, `RealtimeFunction`):** Timeout `10s`. Invoked synchronously by API Gateway — AWS does **not** auto-retry synchronous invocations; idempotency keys guard client `POST /tokens` retries safely.
  - **DynamoDB Stream (`NotifierFunction`):** Asynchronous event source mapping sets `MaximumRetryAttempts: 2`, `BisectBatchOnFunctionError: true`, and `NotifierDeadLetterQueue` so transient errors retry twice without infinite poison-pill loops, backed by atomic `notifiedNear` / `notifiedCalled` claims.
  - **Scheduled (`SweeperFunction`):** Triggered every 1 minute via EventBridge `ScheduleV2`, idempotent via conditional `expected_status=CALLED` writes (`ConflictError` safely ignored).
