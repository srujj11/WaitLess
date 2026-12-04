# WaitLess — Master Interview Guide

## 1-Minute Revision Sheet (Top 15 Points to Remember)
1. **Architecture:** React SPA (S3 + CloudFront OAC) + API Gateway (HTTP v2 + WebSocket v2) + 5 Python 3.12 Lambdas + 4 DynamoDB tables + Cognito + SES + EventBridge + CloudWatch.
2. **Zero AWS Imports in `domain/`:** All core rules (`QueueService`, ETA, analytics, state machine) run in pure Python with injected `QueueRepository`, `Broadcaster`, and `Clock`.
3. **State Machine:** `WAITING -> CALLED -> SERVING -> COMPLETED` (plus `CALLED -> SKIPPED <-> CALLED` and `WAITING/CALLED -> CANCELLED`); strictly one `CALLED` or `SERVING` token per queue day.
4. **Preventing Double-Calls:** `CountersTable` atomic `ADD lastNumber :one` for token numbers + conditional `put_item` (`ConditionExpression="#st = :expected"`) returning `409 Conflict` if raced.
5. **No Full-Table Scans:** Tokens partition by `queueDay = "{queueId}#{YYYY-MM-DD}"`; GSIs cover `tokenId-index`, `owner-index`, `status-index` (`OPEN` queues for sweeper), and `queue-index` (`ConnectionsTable`).
6. **ETA Formula (`ADR 002`):** Rolling **median** of last 10 completed visits (ignores rare 90-min outliers) * people ahead, rounded up; falls back to `default_service_minutes`.
7. **Real-Time (`ADR 005`):** WebSockets push tiny zero-PII `{"type":"queue_updated"}` frames; dead sockets returning `GoneException` (`410`) get deleted; frontend `RealtimeClient` uses 30s pings + jittered exponential backoff + polling fallback.
8. **Notifications (`ADR 006`):** Browser alerts (Notification API only on explicit click, chime, vibrate) + DynamoDB Streams SES notifier with atomic `try_claim_notification` flags and SQS DLQ. No SMS due to India TRAI DLT rules.
9. **No-Show Sweeper:** EventBridge Scheduler (`rate(1 minute)`) invokes `SweeperFunction`, queries `OPEN` queues via `status-index`, skips past-grace `CALLED` tokens conditionally, and alarm monitors missing runs via `TreatMissingData: breaching`.
10. **Analytics:** Multi-day endpoint queries 1..14 `queueDay` partitions (30s DynamoDB memo cache), computes `avg`, `median`, `p90`, no-show %, and `ZoneInfo`-adjusted peak hours; CSV export strips all emails/names.
11. **Privacy:** TV Display Board (`/board/:queueId`) & WebSocket events expose token codes (`A-004`) ONLY—zero names/emails. Tokens carry 30-day TTL; connections carry 2-hour TTL.
12. **Security Hardening:** Stage throttling + strict join throttle (`5 req/s`, burst `10`), 32 KB HTTP / 4 KB WS body caps, CloudFront security headers (`HSTS`, `CSP`, `X-Frame-Options: DENY`, `nosniff`), least-privilege IAM, and Cognito JWT authorizer.
13. **CI/CD & Keyless Deploys:** GitHub Actions runs ruff, eslint, `sam validate --lint`, audits, and an 85% coverage gate (`~94%` actual); `deploy.yml` uses branch-pinned GitHub OIDC (`zero` stored AWS keys).
14. **Observability:** Stdlib JSON logger (`ADR 007`) strips PII keys (`request_id`, `route`, `status`, `duration_ms`, `queue_id`), 14-day CloudWatch log retention, 4-widget dashboard, and 5 SNS alarms.
15. **Honesty Under `ADR 004`:** Synthetic analytics queues are marked `[DEMO DATA]`, SLOs (`docs/slo.md`) are targets rather than live SLAs, and live AWS metrics wait for active account deployment.

---

## Topic-Wise Question Bank (Compiled from Phases 0–9)

### A. Python Architecture & Queue Domain
- **Why isolate `domain/` from AWS SDKs?** Fast unit testing (<1s) with `InMemoryRepository` and `FakeClock` without mocking HTTP/boto3; easy future storage migration.
- **Why inject a `Clock` instead of calling `datetime.now()`?** Deterministic tests for timezone midnight boundaries (`Asia/Kolkata` vs `UTC`), rolling service durations, and exact sweeper grace limits (`5m 00s` vs `5m 01s`).
- **How does priority ordering work?** `WAITING` tokens sort by `(not is_priority, number)` so priority tokens go first while preserving arrival fairness within both groups.
- **Why rolling median instead of mean for ETA (`ADR 002`)?** One 90-minute complex patient spikes a mean; median represents the typical duration.

### B. DynamoDB & Data Modeling
- **Why partition by `queueDay = "{queueId}#{YYYY-MM-DD}"`?** Keeps every query (`list_tokens`, daily stats, multi-day analytics, sweeper) scoped to one clinic day—avoiding hot partitions across years and eliminating `Scan`.
- **How are atomic token numbers generated safely?** `update_item` with `ADD lastNumber :one` on `CountersTable` avoids read-modify-write race conditions.
- **How does `Idempotency-Key` work?** `public.py` checks `IDEM#queueId#key` in `CountersTable` and uses `ConditionExpression="attribute_not_exists(counterKey)"` so network retries on `Join` return the same token instead of issuing two slips.
- **Is DynamoDB TTL exact to the second?** No—TTL runs asynchronously in the background and can lag up to ~48 hours. Use it for storage/privacy lifecycle cleanup, not security expiration.
- **Why enable PITR only on `QueuesTable`?** `QueuesTable` holds long-lived configuration; tokens expire via 30-day TTL, keeping storage overhead minimal.

### C. API, React Frontend & Accessibility
- **How do we prevent accidental queue leaves?** `TokenPage` requires a two-step confirmation ("Leave the queue" -> "Yes, leave queue") and disables the button while in flight.
- **How do mobile/screen-reader visitors get live updates?** Visible high-contrast `StatusBadge`, polite `aria-live` announcements on ticket status shifts, responsive CSS, and browser alerts triggered **only** after clicking **Alert me**.
- **How do TV Display Boards work without login?** `GET /queues/{queueId}` returns only public queue status (`nowServing` and `nextUp` display codes)—zero visitor names or emails.
- **How are charts accessible?** Every Recharts figure pairs unit-labeled axes and high-contrast colors with an expandable semantic HTML `<table>` summary.

### D. Real-Time WebSockets & Automation
- **Polling vs SSE vs WebSocket (`ADR 005`)?** Polling wastes idle polls; SSE is one-way HTTP and unsupported natively by API Gateway Lambda without workarounds; API Gateway WebSocket fits serverless with pay-per-message idle cost and polling fallback.
- **How does serverless broadcast know who is connected?** `$connect`/`subscribe` writes `(connectionId, queueId, ttl)` to `ConnectionsTable` (`queue-index`); `WebSocketBroadcaster` posts via `apigatewaymanagementapi`, removes `GoneException` (`410`) rows, and logs/swallows errors so failed pushes never break `Join` or `Call next`.
- **How does `SweeperFunction` stay safe when run concurrently?** Queries `status-index` (`OPEN` only), computes `now - called_at > grace_minutes`, transitions via conditional `expected_status=CALLED`, and ignores `ConflictError` cleanly.
- **Why DynamoDB Streams + SES instead of inline emails (`ADR 006`)?** Keeps `Call next` fast, isolates SES sandbox failures to `NotifierDeadLetterQueue`, and ensures idempotency via conditional `try_claim_notification`.

### E. CI/CD, Monitoring & Security
- **Why OIDC instead of AWS access keys?** Short-lived JWT tokens pinned to `repo:srujj11/WaitLess:ref:refs/heads/main`; zero long-lived static credentials stored in GitHub.
- **Why 14-day CloudWatch log retention and structured JSON?** Caps log storage growth while keeping `request_id`, `route`, `status`, `duration_ms`, and `queue_id` queryable in Logs Insights (`_FORBIDDEN_PII_KEYS` strips names/emails).
- **Why keep `npm audit` non-blocking (`continue-on-error`)?** Advisories like breaking major upgrades (`react-router-dom` v6 -> v7 for unused SSR paths) require engineering judgement instead of blind `npm audit fix --force`.

---

## 20 Cross-Cutting System Design & Behavioral Questions

1. **Walk me through WaitLess end to end in 2 minutes.**  
   Visitor scans A4 QR -> React app on CloudFront -> `POST /queues/{id}/tokens` -> HTTP API -> `PublicApiFunction` allocates atomic number + saves to `TokensTable` -> pushes zero-PII `queue_updated` over WebSocket -> visitor phone (`useTokenStatus`) + staff console + TV board refresh immediately -> `TokensTable` Stream invokes `NotifierFunction` for near-turn / called SES emails -> `SweeperFunction` skips past-grace no-shows every minute.

2. **Why choose serverless (Lambda + API Gateway + DynamoDB) over EC2/Docker + PostgreSQL? When would you NOT choose it?**  
   Zero idle server patching or monthly EC2/RDS baseline cost for clinics that spike during morning hours and sit empty overnight. I would **not** choose serverless Lambda + DynamoDB for sub-10ms heavy relational joins, complex ad-hoc BI SQL queries, or steady 24/7 high CPU workloads where reserved containers become cheaper.

3. **Why DynamoDB instead of MySQL/Postgres here? What did you give up?**  
   Single-digit ms key-value/partition lookups, `PAY_PER_REQUEST` pricing, native TTL, and DynamoDB Streams for event-driven emails. We gave up flexible multi-column SQL `JOIN`s, ad-hoc `GROUP BY` analytics (solved with `queueDay` partition queries + optional Stream pre-aggregation), and multi-table ACID foreign keys.

4. **How would WaitLess scale to 1 million visitors/day? What breaks first?**  
   First bottleneck: sequential loop in `WebSocketBroadcaster` posting to tens of thousands of connections on one hot queue (>10s Lambda timeout), plus on-demand analytics re-querying 10k+ tokens per day. Fix: publish broadcasts to SQS/SNS worker batches of 100 connections, pre-aggregate daily/hourly `STATS#` counters via DynamoDB Streams, and use DAX/CloudFront micro-caching on public `GET /queues/{id}`.

5. **How much does this architecture cost to run, and how did you control spending?**  
   $0 locally. In AWS `ap-south-1` at student demo traffic: DynamoDB on-demand, API Gateway HTTP/WS, Lambda (1M req/mo free), EventBridge Scheduler (~43.8k/mo vs 14M free), S3/CloudFront, and SES stay inside AWS Free Tier; avoided NAT Gateways (~$32/mo), RDS (~$15/mo), WAF (~$5/mo), and set 14-day CloudWatch Log retention.

6. **What was the hardest technical problem, and how did you verify the fix?**  
   Preventing race conditions across concurrent staff clicks (`Call next`) and scheduled sweeps (`SweeperFunction`) without database locks—solved with `expected_status` conditional `put_item` writes in `DynamoRepository`, verifying `ConditionalCheckFailedException -> ConflictError` directly with `moto` and `test_sweeper.py`.

7. **How do you guarantee two staff never call the same visitor token?**  
   `QueueService.call_next` checks `_ensure_no_active_token` and passes `expected_status=TokenStatus.WAITING` down to DynamoDB `ConditionExpression="attribute_exists(queueDay) AND #st = :expected"`. Whichever request hits DynamoDB second receives `ConflictError` (`409`).

8. **What happens if a clinic's Wi-Fi drops right after staff calls a visitor?**  
   `RealtimeClient` detects socket closure, switches badge to `○ Reconnecting`, falls back to 5s HTTP polling, retries WebSocket with exponential backoff + jitter (`1s..30s`), and resynchronizes state cleanly as soon as signal returns.

9. **How do you secure WaitLess, and what risks remain?**  
   Cognito JWT authorizer + `ownerId` tenant isolation, `96-bit` unguessable `tok_...` URLs, HTTP route throttling (`5 req/s` on join), 32 KB / 4 KB payload caps, CloudFront security headers, zero-PII logs, and GitHub OIDC deploys. Remaining gaps (`docs/limitations.md`): no CAPTCHA/WAF against distributed IP join spam and Cognito MFA kept optional.

10. **How did you test WaitLess at every layer?**  
    Unit tests on pure domain rules (`InMemoryRepository` + `FakeClock`), `moto` integration tests against real DynamoDB semantics/GSIs/TTL/conditional writes, YAML SAM security/IAM/alarm tests (`test_sam_template.py`), API end-to-end `smoke_test.py` against `dev_server.py`, and frontend Vitest + Testing Library tests (`~94%` Python coverage, `45` frontend tests).

11. **Why p90/p95 instead of mean averages for both analytics and SLOs?**  
    A clinic where 90 patients wait 5 minutes and 10 patients wait 45 minutes has an average of 9 minutes—hiding real frustration. `p90` and `p95` surface tail latency directly.

12. **How do you keep visitor PII private across 4 screens and 5 Lambdas?**  
    Strict separation of serializers: `serialize_queue_status` (Board/Join) emits display codes only; `WebSocketBroadcaster` sends `{type, queueId, reason}` only; `serialize_analytics` (CSV export) strips names & emails; `common/logging.py` filters PII keys; 30-day TTL purges old tokens.

13. **Which design decision are you least sure about, and why?**  
    Computing multi-day analytics on demand (`get_queue_analytics` querying up to 14 partitions) vs maintaining live Stream summary items from day one. It kept our write path dead simple and covers clinic scales effortlessly, though high-volume hospitals would need Stream pre-aggregation.

14. **How would you add SMS or WhatsApp notifications in India?**  
    Complete TRAI DLT entity/header/template registration (for SMS) or Meta WhatsApp Business template approval, add a notification preference field on join, and invoke the approved messaging API inside `NotifierFunction` behind an adapter protocol alongside `SesEmailSender`.

15. **How would you support multiple receptionists and doctors sharing one organization?**  
    Introduce an `Organizations` and `QueueMemberships` mapping (`(orgId, userSub) -> role`), add Cognito group/custom claims or membership lookup in `StaffApiFunction`, and replace `queue.owner_id == user` checks with role-based permissions (`VIEW_ANALYTICS`, `MANAGE_TOKENS`, `ADMIN_SETTINGS`).

16. **If a deploy breaks production right now, what are your first 4 steps?**  
    (1) Open CloudWatch Logs Insights query **"Errors in the last hour"** in `docs/runbook.md` using the failing `request_id` or alarm alert; (2) check CloudWatch Dashboard for DynamoDB throttles vs Lambda 5xx spikes; (3) revert offending commit or deploy previous clean tag (`git revert` on `main`); (4) run `scripts/smoke_test.py` to confirm green health.

17. **What happens if `NotifierFunction` keeps crashing on one malformed email?**  
    `TokenStream` limits `MaximumRetryAttempts: 2` with `BisectBatchOnFunctionError: true` (splitting bad batches in half so valid records succeed) and routes permanent failures to `NotifierDeadLetterQueue` (triggering `NotifierDlqAlarm`).

18. **Why wasn't a browser Service Worker / Web Push added?**  
    VAPID key management and Service Worker lifecycle caching add significant complexity for first-time walk-in visitors; pairing foreground Web Alerts (`useTurnAlerts`) with SES email (`NotifierFunction`) covers both phone-in-hand and background visitors cleanly.

19. **What surprised you most while building WaitLess?**  
    How clean local testing becomes once `Clock` and `QueueRepository` are pure interfaces—running all 136 backend tests including concurrency checks, analytics, and `moto` DynamoDB mocks in ~8 seconds with zero cloud spend.

20. **Which parts did AI tools help with, and how did you verify and understand them?**  
    I used an AI coding assistant step-by-step across the 10-phase roadmap while enforcing strict verification gates on every step: reading and reviewing each generated diff, inspecting architecture decisions (`docs/decisions/`), verifying behavior through automated tests (`pytest` with `~94%` coverage, `moto`, `vitest`, `sam validate`), and maintaining plain-English explanation guides (`docs/learn/phase-00` through `phase-10`) so I can defend every trade-off on a whiteboard without guessing.
