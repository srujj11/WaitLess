# Phase 9 — CI/CD, Monitoring & Security (Explained Simply)

> **Option A Status (ADR 004):** All CI workflows (`.github/workflows/ci.yml`, `.github/workflows/deploy.yml`), Dependabot, structured request logging (`request_id`, `route`, `status`, `duration_ms`, `queue_id`), SAM CloudWatch dashboard + alarms + SNS topic, API throttling + CloudFront security headers, DynamoDB PITR, runbook, SLOs, and security threat model are implemented and unit-tested locally. Live GitHub OIDC role assumption, AWS CloudWatch alarm triggers, and live `deploy.yml` runs await AWS account sign-in.

## The one-line summary
Automated safety nets turn WaitLess from "runs on my laptop" into production-grade operations: CI catches bugs and vulnerable libraries early, OIDC deploys cleanly without stored secret keys, structured logs and alarms spot trouble fast, and security headers + rate limits keep bad traffic out.

## Part 9.1 — Stronger CI & Dependabot
### What we built (in simple words)
We upgraded `.github/workflows/ci.yml` to enforce a minimum **85% backend coverage gate** (current measured coverage: **94%**), validate `infra/template.yaml` with `sam validate --lint`, run `pip-audit` and `npm audit --omit=dev --audit-level=high`, and added `.github/dependabot.yml` for weekly dependency PRs across `pip`, `npm`, and `github-actions`.

### Why security audit warnings need judgement (not blind `--force`)
Running `npm audit --omit=dev --audit-level=high` flagged advisories inside `react-router` (`6.0.0 - 7.18.2`) whose only automatic fix (`npm audit fix --force`) upgrades `react-router-dom` from v6 to breaking v7. Because WaitLess does not use SSR hydration (`deserializeErrors`) or untrusted redirect props, blind `--force` would break routing without reducing real risk—so CI runs `npm audit` with `continue-on-error: true` to keep advisories visible while humans evaluate upgrades cleanly.


## Part 9.2 — Continuous deployment with OIDC
### What we built (in simple words)
`.github/workflows/deploy.yml` runs automatically on pushes to `main` (only after `ci.yml` passes), assumes a deploy-only AWS IAM role via short-lived GitHub **OIDC** tokens (`production` environment), deploys backend + infrastructure with SAM, builds and syncs the React frontend to S3 + CloudFront, and runs `scripts/smoke_test.py` against the live API.

### Where to find it in the code
- `docs/deploy-oidc.md` — exact OIDC provider setup and branch-pinned IAM trust policy.
- `.github/workflows/deploy.yml` — full CI -> OIDC -> SAM -> S3/CloudFront -> smoke test workflow.


## Part 9.3 — Structured logging and log retention
### What we built (in simple words)
Every Lambda (`PublicApi`, `StaffApi`, `Realtime`, `Notifier`, `Sweeper`) now writes compact JSON log lines with `request_id`, `route`, `status`, `duration_ms`, and `queue_id` while automatically stripping visitor names and emails (`_FORBIDDEN_PII_KEYS`). CloudWatch Logs retention is capped at **14 days** so old logs don't accumulate monthly bills (`ADR 007`).

### Where to find it in the code
- `backend/src/waitless/common/logging.py` & `http.py` (`trace_lambda`, `log_request`, `log_event`)
- `docs/decisions/007-structured-logging-custom-vs-powertools.md`
- `docs/runbook.md` — CloudWatch Logs Insights queries
- `infra/template.yaml` — `AWS::Logs::LogGroup` with `RetentionInDays: 14`


## Part 9.4 — CloudWatch dashboard and alarms
### What we built (in simple words)
`infra/template.yaml` creates a 4-widget CloudWatch dashboard (`WaitLessDashboard`: Lambda invocations/errors, p95 durations, HTTP API 4XX/5XX/latency, WebSocket & DynamoDB throttles) plus 5 alarms routed to an SNS email topic (`AlertsTopic`), documented in [docs/runbook.md](../runbook.md).

### Why `SweeperMissedScheduleAlarm` uses `TreatMissingData: breaching`
If EventBridge Scheduler stops running completely, Lambda produces zero metrics (`INSUFFICIENT_DATA`). Setting `TreatMissingData: breaching` ensures silence itself wakes the operator within 10 minutes instead of hiding a broken cron.

### Where to find it in the code
- `infra/template.yaml` & `backend/tests/test_sam_template.py`
- `docs/runbook.md` (Section 2: alarm response steps)


## Part 9.5 & Part 9.6 — Security hardening & reliability targets
### What we built (in simple words)
We added stricter route-level rate limiting (`5 req/s` rate, `10` burst) on `POST /queues/{queueId}/tokens` to slow down join spam, attached a CloudFront Response Headers Policy (`HSTS`, `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Content-Security-Policy`), turned on DynamoDB Point-in-Time Recovery (`PITR`) for `QueuesTable`, documented our threat model in [docs/security.md](../security.md), and published SLO targets (not live claims) in [docs/slo.md](../slo.md).

## Interview Questions & Answers (Phase 9)

1. **CI vs CD — what is the difference? Show it using our two workflows.**  
   **Continuous Integration (`ci.yml`)** verifies every PR and push automatically: lint (`ruff`, `eslint`), unit/integration tests + 85% coverage gate, SAM lint, dependency audits, and Vite production build. **Continuous Deployment (`deploy.yml`)** runs only after CI passes on `main`, assumes AWS OIDC credentials, deploys `infra/template.yaml`, publishes frontend assets to S3/CloudFront, and runs `smoke_test.py`.

2. **Why OIDC instead of storing AWS access keys in GitHub? What can go wrong with stored keys?**  
   Long-lived static keys sit in repo secrets forever; if accidentally printed, leaked, or left unrotated, an attacker gets continuous AWS access until revoked. OIDC lets GitHub issue a single-run JWT exchanged for temporary AWS credentials valid only for minutes.

3. **How does the trust policy restrict which repo/branch can deploy?**  
   IAM checks `token.actions.githubusercontent.com:sub == "repo:srujj11/WaitLess:ref:refs/heads/main"` and `:aud == "sts.amazonaws.com"`, blocking forks, pull requests, and other branches from assuming the deploy role.

4. **What are structured logs and why are they better than plain text logs?**  
   Instead of free-form text sentences requiring fragile regexes, structured logs emit one JSON object per line (`request_id`, `route`, `status`, `duration_ms`, `queue_id`) so CloudWatch Logs Insights filters, sorts, and charts `p95` latencies directly.

5. **Name the main Lambda metrics you monitor and what each tells you.**  
   `Invocations` (traffic or missed cron heartbeat), `Errors` (unhandled 5xx exceptions), `Duration` (`p95` cold-start/execution speed approaching timeout), and `Throttles` (concurrency pressure).

6. **What is an alarm and what happens after it triggers in our system?**  
   A CloudWatch Alarm watches a metric threshold over an evaluation window (e.g. `PublicApiErrorsAlarm` when `Errors >= 1` over 5 min, or `SweeperMissedScheduleAlarm` on missing invocations over 10 min) and publishes state changes (`ALARM` / `OK`) to SNS `AlertsTopic`.

7. **What is SNS, and how did you use it?**  
   Amazon Simple Notification Service (`AWS::SNS::Topic`) is a pub/sub fan-out bus. CloudWatch Alarms publish alert notifications to `AlertsTopic`, which delivers alert emails cleanly when `AlarmEmail` is subscribed.

8. **How do you keep personal data out of logs?**  
   `common/logging.py` enforces an allowlisted structured schema (`request_id`, `route`, `status`, `duration_ms`, `queue_id`) and explicitly strips forbidden PII keys (`visitorName`, `visitorEmail`, `email`, `Authorization`).

9. **What is rate limiting/throttling? Where did you apply it and why more strictly on "join"?**  
   Throttling caps requests per second (`DefaultRouteSettings`: 25 req/s, burst 50) so floods don't exhaust concurrency or bills. `POST /queues/{queueId}/tokens` gets tighter limits (`5 req/s`, burst `10`) because joining is public/unauthenticated and creates database writes (`Counters` + `Tokens`).

10. **Explain three security headers you added and what attack each helps prevent.**  
    `Strict-Transport-Security` forces HTTPS to block downgrade/MITM attacks; `X-Frame-Options: DENY` + CSP `frame-ancestors 'none'` blocks clickjacking; `Content-Security-Policy` + `X-Content-Type-Options: nosniff` prevents unauthorized scripts (XSS) and MIME-type sniffing.

11. **What is least privilege? Give two examples from the project.**  
    Granting every function only the exact AWS actions and resources it needs: `RealtimeFunction` can manage `ConnectionsTable` and read `QueuesTable` (zero access to `TokensTable` or SES), while `NotifierFunction`'s `ses:SendEmail` is scoped strictly to the single verified `SenderEmail` ARN.

12. **How do you protect against someone guessing another visitor's token link?**  
    Each token uses `secrets.token_urlsafe(12)` prefixed with `tok_` (~96 bits of cryptographic entropy), making URL enumeration computationally infeasible.

13. **What is an SLO? Why call our numbers "targets"?**  
    A Service Level Objective is an explicit reliability goal (like `>= 99.5%` join success or `<= 500ms` p95 API latency). Under Option A (`ADR 004`), WaitLess hasn't run live AWS load yet, so stating targets honestly avoids mistaking goals for measured production SLAs.

14. **A deploy breaks production. What do you do, step by step?**  
    Check the **Errors in the last hour** Logs Insights query and alarm runbook (`docs/runbook.md`), inspect `git diff` on the latest commit on `main`, roll back cleanly by re-deploying the last good tag (e.g. `git revert` on `main` or deploying `phase-X-complete`), and confirm recovery via `scripts/smoke_test.py`.

15. **What does Dependabot do, and why do audit warnings still need human judgement?**  
    Dependabot (`.github/dependabot.yml`) opens weekly PRs when pip, npm, or GitHub Action versions advance. Tools like `npm audit` sometimes flag transitive bugs or suggest breaking major upgrades (`react-router-dom` v6 -> v7) for code paths an app doesn't expose—engineers review reachability and compatibility before upgrading rather than blindly forcing breaking updates.

## 30-second interview pitch (Phase 9)
> "WaitLess ships production CI/CD and observability out of the box: `.github/workflows/ci.yml` enforces ruff, ESLint, SAM lint, dependency audits, and an 85% Python coverage gate (currently ~94%), while `deploy.yml` uses branch-pinned GitHub OIDC with zero stored AWS keys. Every Lambda emits zero-PII JSON logs with 14-day retention feeding CloudWatch Dashboards and 5 SNS alarms, backed by route throttling on join, CloudFront security headers, least-privilege IAM, and DynamoDB PITR on `QueuesTable`."
