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
