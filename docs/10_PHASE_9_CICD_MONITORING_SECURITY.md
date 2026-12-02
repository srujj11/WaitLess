# Phase 9 â€” CI/CD, Monitoring & Security

**Goal:** Make the project behave like a real production system: auto-deploy on push, dashboards and alarms, and a security pass.
**You (the Owner) will learn:** continuous deployment with OIDC (no long-lived AWS keys), CloudWatch metrics/logs/alarms, structured logging, throttling, secure headers, dependency scanning.
**Needs AWS?** Yes.
**Explanation file to maintain:** `docs/learn/phase-09-cicd-monitoring-security.md`

---

## Part 9.1 â€” Stronger CI

**Build:** extend `.github/workflows/ci.yml`:
- Cache pip/npm, run on pull requests and `main`.
- Add coverage reporting for backend (fail if below an agreed minimum, e.g. 80% â€” pick a realistic number from current coverage and document it).
- Add `sam validate --lint` and `pip-audit` + `npm audit --audit-level=high` as checks (explain that audit warnings need judgement, not blind fixing).
- Add `.github/dependabot.yml` for pip, npm and GitHub Actions weekly updates.

**Done when:** CI is green and a deliberately broken test (on a temporary branch, not `main`) is shown to fail the pipeline, then removed.
**Commits:** `ci: add caching, coverage threshold and sam lint` â†’ `ci: add dependency audits and dependabot config`

## Part 9.2 â€” Continuous deployment with OIDC

**Build:**
- ðŸ‘¤ USER ACTION: in AWS, create the **GitHub OIDC identity provider** and an **IAM role** that only the Owner's repo (and only the `main` branch) can assume, with deploy-only permissions. Antigravity provides the exact trust policy JSON and steps; the Owner stores the role ARN as a GitHub repository variable. **No AWS access keys are stored in GitHub.**
- `.github/workflows/deploy.yml`: on push to `main` after CI passes â†’ assume role via OIDC â†’ `sam build && sam deploy --no-confirm-changeset` â†’ build and sync frontend â†’ CloudFront invalidation â†’ run `scripts/smoke_test` against the live URL.
- Use a GitHub **Environment** (`production`) so the Owner can optionally add manual approval.
- Fail loudly with clear logs; never print secrets.

**Done when:** pushing a tiny change to `main` deploys automatically and the smoke test passes in the workflow.
**Commits:** `docs(infra): add oidc role setup guide` â†’ `ci: add automated deploy workflow with oidc and smoke test`

## Part 9.3 â€” Structured logging and tracing basics

**Build:**
- Make sure every Lambda logs **JSON lines** with: `request_id`, `route`, `status`, `duration_ms`, `queue_id` (never names/emails). Add a tiny decorator/middleware in `common/` that logs start, end and errors.
- Optional: enable **AWS Lambda Powertools** *or* keep the custom logger â€” pick one, write an ADR.
- Set CloudWatch **log retention** (e.g. 14 days) in the SAM template (default is "never expire" = cost creeping up).
- Add CloudWatch Logs Insights example queries to `docs/runbook.md` (errors in last hour, slowest requests, top routes).

**Commits:** `feat(common): add structured request logging for lambdas` â†’ `chore(infra): set log retention and document logs insights queries`

## Part 9.4 â€” Dashboard and alarms

**Build (in SAM):**
- **CloudWatch dashboard**: Lambda invocations/errors/duration (p95), API 4XX/5XX and latency, DynamoDB throttled requests, WebSocket connection count/messages, sweeper and notifier errors.
- **Alarms** â†’ **SNS email topic** (ðŸ‘¤ USER ACTION: confirm the subscription email): Lambda errors > 0 over 5 min, API 5XX > threshold, DynamoDB throttling, sweeper not running (no invocations in 10 min), notifier failures.
- `docs/runbook.md`: for each alarm, "what it means" and "what to do first".
- Test one alarm deliberately (e.g. temporary forced error on a test route in a dev stack, then remove) and record what happened.

**Done when:** the Owner receives a real alarm email during the test.
**Commits:** `feat(infra): add cloudwatch dashboard` â†’ `feat(infra): add alarms with sns email notifications` â†’ `docs: add alarm runbook`

## Part 9.5 â€” Security hardening pass

**Do and document in `docs/security.md` (checklist style, each item marked done/not done honestly):**
- **Throttling:** API Gateway route/stage throttles; stricter on `POST /queues/{id}/tokens` (join) to reduce spam. Consider a simple per-queue daily cap already in `max_waiting`.
- **Input validation review:** length limits, type checks, body size limits on every endpoint and WebSocket message.
- **CORS** locked to the CloudFront domain only.
- **CloudFront response headers policy:** `Strict-Transport-Security`, `X-Content-Type-Options`, `X-Frame-Options`/frame-ancestors, `Referrer-Policy`, and a sensible `Content-Security-Policy` (test that the app still works).
- **IAM review:** list each function's permissions; remove anything unused.
- **Secrets & PII review:** search the repo history and logs for accidental secrets or personal data.
- **Authorization tests:** staff A cannot read or change staff B's queue (already tested â€” re-run and add any missing cases).
- **Abuse thinking** (short threat model table): spam joins, token guessing (tokens are long random ids), priority abuse, staff account takeover, DoS. For each: risk, mitigation, remaining gap.

**Commits:** `feat(infra): add api throttling and security headers` â†’ `test(api): add missing authorization and validation tests` â†’ `docs: add security checklist and threat model`

## Part 9.6 â€” Reliability touches

**Build (keep what's cheap and simple; document anything skipped and why):**
- DynamoDB **point-in-time recovery** for the queues table (check cost; explain what it protects against).
- Make sure Lambda **timeouts and retry behaviour** are deliberate (REST handlers don't auto-retry; stream/async ones do â€” explain).
- Add a **post-deploy smoke test** result badge or summary in the workflow.
- `docs/slo.md`: 3 simple targets (e.g. "join succeeds 99.5% of the time", "live update arrives under 2s for 95%"), and how you'd measure them. Mark them as *targets*, not claims.

**Commit:** `feat(infra): enable pitr and document reliability and slo targets`

## Part 9.7 â€” Explanation

**Build:** complete `docs/learn/phase-09-cicd-monitoring-security.md`.
**Commit:** `docs: add phase 9 explained notes`

---

## Phase 9 wrap-up
Tag `phase-9-complete`. Phase Report: link to the green deploy workflow run, dashboard screenshot request, security checklist summary.

## Seed interview questions
1. CI vs CD â€” what is the difference? Show it using our two workflows.
2. Why OIDC instead of storing AWS access keys in GitHub? What can go wrong with stored keys?
3. How does the trust policy restrict which repo/branch can deploy?
4. What are structured logs and why are they better than plain text logs?
5. Name the main Lambda metrics you monitor and what each tells you.
6. What is an alarm and what happens after it triggers in our system?
7. What is SNS, and how did you use it?
8. How do you keep personal data out of logs?
9. What is rate limiting/throttling? Where did you apply it and why more strictly on "join"?
10. Explain three security headers you added and what attack each helps prevent.
11. What is least privilege? Give two examples from the project.
12. How do you protect against someone guessing another visitor's token link?
13. What is an SLO? Why call our numbers "targets"?
14. A deploy breaks production. What do you do, step by step?
15. What does Dependabot do, and why do audit warnings still need human judgement?
