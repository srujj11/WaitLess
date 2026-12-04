# Phase 10 — Polish & Portfolio (Explained Simply)

## What Phase 10 Accomplished
We turned WaitLess from a working codebase into a complete, interview-ready engineering portfolio:
- Rewrote `README.md` with clear architecture diagrams, setup commands, and verified metrics (`~94%` Python coverage, zero static secrets).
- Compiled all 7 ADRs (`docs/decisions/README.md`), architectural overview (`docs/architecture/overview.md`), honest limitations (`docs/limitations.md`), 2-min & 5-min demo scripts + safe reset (`docs/demo-script.md`, `scripts/reset_demo.py`), resume pack + STAR stories (`docs/resume-pack.md`), master interview guide (`docs/INTERVIEW_GUIDE.md`), teardown steps (`docs/teardown.md`), and `CHANGELOG.md`.

## Interview Questions & Answers (Phase 10)

1. **Give me a 60-second overview of WaitLess.**  
   See the spoken 60-second pitch in [docs/resume-pack.md](../resume-pack.md): QR join with zero app install, pure-Python state machine + rolling-median ETA, conditional DynamoDB writes, WebSocket live updates with polling fallback, event-driven SES emails & EventBridge no-show sweeper, multi-day Recharts analytics, and OIDC CI/CD.

2. **What was the hardest technical problem and how did you solve it?**  
   Preventing double-calls and duplicate token slips under concurrent load (`Call next` races and retries) via DynamoDB atomic `ADD` counters, `Idempotency-Key` deduplication, and `ConditionExpression="#st = :expected"` optimistic concurrency (`ConflictError` -> HTTP 409).

3. **What would you change if this had to serve a hospital chain with 1 million visitors a month?**  
   Fan out WebSocket notifications through SQS/SNS batches instead of one synchronous broadcaster loop, pre-aggregate daily/hourly `STATS#` rows from the DynamoDB Stream, add org-level multi-staff RBAC, and attach AWS WAF + CloudFront micro-caching on public status lookups.

4. **Which design decision are you least sure about, and why?**  
   Querying up to 14 `queueDay` partitions on demand for analytics vs maintaining pre-aggregated stream counters from day one—on-demand is simpler and accurate at clinic scale, but pre-aggregation scales better once a clinic crosses thousands of daily tokens.

5. **How did you test the project at each layer?**  
   Domain unit tests (`InMemoryRepository` + `FakeClock`), DynamoDB integration tests (`moto`), YAML SAM security/IAM checks (`test_sam_template.py`), structured log & authz checks, end-to-end API smoke test (`smoke_test.py`), and 45 React + hook Vitest specs (`~94%` backend coverage).

6. **How did you keep cloud costs under control?**  
   Serverless `PAY_PER_REQUEST` DynamoDB, zero NAT Gateways/RDS/paid WAF, EventBridge `rate(1 minute)` (~0.3% of the 14M monthly free tier), 14-day CloudWatch log retention, 2-hour/30-day DynamoDB TTLs, and strict Free Tier safety (`ADR 004` + `docs/teardown.md`).

7. **What did you learn that surprised you?**  
   Dependency injection (`QueueRepository`, `Broadcaster`, `Clock`) makes cloud-heavy workflows deterministic and fast to test locally without deploying a single AWS resource until ready.

8. **How would you add SMS or WhatsApp notifications in India?**  
   Complete TRAI DLT entity/header/template registration (for SMS) or Meta WhatsApp Business template approval, store opt-in channel flags, and implement an adapter alongside `SesEmailSender` in `NotifierFunction`.

9. **How would you support multiple staff members per organisation?**  
   Model `Organizations` and `QueueMemberships` (`(orgId, userSub) -> role`) with Cognito group claims or DynamoDB membership checks in `StaffApiFunction` instead of single-user `queue.owner_id` ownership.

10. **If a recruiter opens only your README, what should they understand within a minute?**  
    What problem WaitLess solves (waiting-room lines), how the architecture works (Mermaid diagram + tech table), honest cloud status (`ADR 004`), and how to run & verify tests locally in seconds.

11. **How did you use AI tools while building this, and how do you make sure you understand the code?**  
    WaitLess was built phase-by-phase with an AI coding agent acting under strict verification rules: every diff passed linters and tests (`136` backend + `45` frontend), real AWS constraints (`ADR 004`) were respected without fabricated metrics, and plain-English explanation guides (`docs/learn/phase-00` through `phase-10`) plus `docs/INTERVIEW_GUIDE.md` capture the reasoning behind every design choice.
