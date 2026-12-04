# WaitLess — Resume Pack, LinkedIn Copy & STAR Stories

> **Honesty Rule (`ADR 004`):** Only real, verified counts from this repository are included below (`15` HTTP endpoints, `5` WebSocket routes, `5` Lambdas, `4` DynamoDB tables, `5` CloudWatch alarms, `~94%` Python test coverage). Live cloud metrics not yet deployed use `[MEASURE THIS]` placeholders.

---

## 1. Full Resume Entry (3 Bullets)

**WaitLess — Serverless Virtual Queue & Token System** | [GitHub](https://github.com/srujj11/WaitLess)  
*Python 3.12, React 18, AWS (SAM, Lambda, API Gateway HTTP & WebSocket, DynamoDB, Cognito, SES, EventBridge, S3/CloudFront), GitHub Actions (OIDC)*
- Architected a pure-Python domain engine and 15-endpoint REST API + 5-route WebSocket service (`[MEASURE THIS ms]` live p95 fan-out via `scripts/realtime_load_test.py`) using atomic DynamoDB token counters, conditional state writes (`409 Conflict` guards), and adaptive polling fallback.
- Engineered event-driven automation with DynamoDB Streams (`NotifierFunction` -> idempotent SES alerts + SQS DLQ) and EventBridge Scheduler (`SweeperFunction` scanning only `OPEN` queues via GSI), keeping PII out of TV boards, WebSocket frames, logs, and CSV exports.
- Automated quality and deployment pipelines via GitHub Actions CI (`ruff`, `eslint`, `sam validate --lint`, `136` pytest + `45` Vitest tests, **~94%** backend coverage) and branch-pinned OIDC deploys, backed by CloudWatch Dashboards, `5` SNS alarms, CloudFront security headers, and API throttling.

---

## 2. Short 2-Line Version (Space-Constrained Resumes)
**WaitLess — Serverless Virtual Queue System** *(Python, React, AWS SAM, DynamoDB, WebSockets, CI/CD)*  
Built a full-stack QR queue platform with real-time WebSockets + polling fallback, priority token state machine, event-driven SES emails & EventBridge no-show sweeper, multi-day Recharts analytics, GitHub OIDC CI/CD, and **~94%** backend test coverage.

---

## 3. LinkedIn Project Description & GitHub About
- **GitHub Short Description:** Skip the physical line — serverless Virtual Queue & Token System built with Python 3.12, React 18, DynamoDB, WebSockets, AWS SAM, and GitHub Actions.
- **GitHub Topics:** `aws-sam`, `serverless`, `dynamodb`, `python`, `react`, `websockets`, `event-driven`, `virtual-queue`, `github-actions`, `oidc`
- **LinkedIn Summary:** Built **WaitLess**, a QR-first virtual queue platform for clinics and service counters. Visitors join with zero app download, track live position and rolling-median ETA over WebSockets (with automatic polling fallback), and opt into browser or SES email turn alerts. Staff operate a Cognito-protected console, print A4 QR posters, auto-skip no-shows via EventBridge Scheduler, and inspect multi-day wait/service p90 analytics—all defined as AWS SAM IaC with structured JSON logs, CloudWatch alarms, OIDC CI/CD, and ~94% Python test coverage.

---

## 4. "Tell Me About Your Project" (Spoken 60-Second Pitch)
> "WaitLess solves crowded waiting rooms at clinics and service counters. Instead of standing near a desk to hear their name, a visitor scans a printable QR poster, enters their name, and gets a digital ticket with live queue position and a rolling-median wait estimate. Under the hood, the backend separates pure Python domain rules from thin AWS Lambda handlers and DynamoDB tables using single-partition `queueDay` keys, atomic token counters, and optimistic conditional writes so concurrent staff clicks never double-call the same patient. Updates push over API Gateway WebSockets with a 2-hour TTL connection registry and fall back smoothly to polling if Wi-Fi drops. DynamoDB Streams trigger an idempotent SES email notifier with an SQS dead-letter queue, EventBridge Scheduler auto-skips no-shows every minute, and GitHub Actions enforces lint, ~94% test coverage, SAM validation, and keyless OIDC deployment."

---

## 5. Four Real Engineering STAR Stories (From Repo History)

### Story 1: Preventing Race Conditions on Simultaneous "Join" and "Call Next"
- **Situation:** In a multi-staff or busy walk-in clinic, two visitors arriving simultaneously could overwrite the same token number, or two receptionists clicking **Call next** at the same instant could assign different counters to one patient.
- **Task:** Guarantee monotonic daily token numbers and single-owner transitions without locking a relational database.
- **Action:** Used DynamoDB atomic `ADD lastNumber :one` on `CountersTable` for sequential numbering (`1, 2, 3...`), `Idempotency-Key` deduplication for flaky mobile retries, and `ConditionExpression="attribute_exists(queueDay) AND #st = :expected"` in `DynamoRepository.save_token` (plus checking no other `CALLED`/`SERVING` token exists). Verified concurrent conflicts with explicit `ConflictError` (`409`) tests and concurrency-safe no-show sweeps in `test_dynamodb_repository.py` and `test_sweeper.py`.
- **Result:** Duplicate joins are prevented cleanly, and simultaneous staff state changes reliably fail safely on the second writer rather than corrupting queue order.

### Story 2: Real-Time Push on Stateless Lambda Without Losing Spotty Mobile Browsers
- **Situation:** Clinic waiting rooms often have flaky Wi-Fi and mobile browsers that sleep tabs; serverless Lambdas also sleep between requests and cannot hold open WebSocket sockets in memory.
- **Task:** Deliver sub-second queue updates when staff act while staying serverless and resilient offline.
- **Action:** Added API Gateway WebSocket routes (`$connect`, `$disconnect`, `subscribe`, `ping`) backed by `waitless-connections` in DynamoDB with a `queue-index` GSI and 2-hour TTL (`handlers/realtime.py`). Built `WebSocketBroadcaster` to push minimal PII-free `{type, queueId, reason}` events and delete `GoneException` (`410`) rows automatically. On the frontend, `RealtimeClient` sends 30s heartbeats, reconnects with jittered exponential backoff (`1s -> 30s`), and pairs with `useQueueRealtime` to revert to 4–5s polling whenever sockets disconnect.
- **Result:** Instant live UI refreshes when connected (`● Live`), graceful degraded fallback (`○ Polling` / `○ Reconnecting`) when blocked, and zero bloated stale connection rows.

### Story 3: Decoupling Slow Email Delivery & Making Retries Strictly Idempotent
- **Situation:** Sending SES emails directly inside `POST /queues/{id}/call-next` would slow staff interactions and risk failing token transitions when an email address is invalid or bounced in SES Sandbox.
- **Task:** Make email notifications asynchronous, privacy-respecting, and safe against Lambda stream retries duplicating alerts.
- **Action:** Enabled DynamoDB Streams (`NEW_AND_OLD_IMAGES`) on `TokensTable` wired to `NotifierFunction` with `MaximumRetryAttempts: 2`, `BisectBatchOnFunctionError: true`, and `NotifierDeadLetterQueue`. Implemented `try_claim_notification` using conditional `update_item` (`attribute_not_exists(#flag) OR #flag = :false`) before invoking `ses:SendEmail`, with zero tracking pixels in HTML templates.
- **Result:** Replaying identical stream batches produces **0 duplicate emails**, SES sandbox failures isolate per recipient without crashing the batch, and staff **Call next** latency stays unaffected.

### Story 4: Catching Security & Operational Gaps During Local-First Testing (`ADR 004` + CI Audits)
- **Situation:** An account block halted live AWS console deployment mid-project, and adding frontend dependencies (`recharts`, `react-router-dom`) triggered high severity advisories in `npm audit`.
- **Task:** Maintain strict engineering rigor, avoid fabricating live cloud numbers, and evaluate audit warnings intelligently without breaking production stability.
- **Action:** Formalized `ADR 004` (local-first `InMemoryRepository` + `moto` AWS integration suites + clear `[PENDING AWS DEPLOYMENT]` markers instead of fake metrics), added `pytest-cov` (`85%` gate, `~94%` actual), `sam validate --lint`, `pip-audit`, and `git grep` secret scans. Evaluated `npm audit`'s suggestion (`--force` upgrading `react-router-dom` from v6 to breaking v7) and verified the advisory paths (`deserializeErrors` SSR hydration) weren't used, documenting the review clearly in CI instead of blindly forcing breaking updates.
- **Result:** Honest, verifiable portfolio codebase that passes 100% locally and stays ready for keyless GitHub OIDC deployment as soon as an AWS account is linked.
