# Changelog

All notable milestones across WaitLess phases (from local foundation to `v1.0.0` release).

## [1.0.0] — 2026-12-04

### Phase 10 — Polish & Portfolio
- Rewrote `README.md` with architecture diagram, honest Free Tier cost breakdown, quick start, and project map.
- Finalized `docs/architecture/overview.md`, `docs/decisions/README.md` (7 ADRs), and `docs/limitations.md`.
- Added interview demo scripts (`docs/demo-script.md`), safe demo reset script (`scripts/reset_demo.py`), resume pack (`docs/resume-pack.md`), master interview guide (`docs/INTERVIEW_GUIDE.md`), and teardown instructions (`docs/teardown.md`).

### Phase 9 — CI/CD, Monitoring & Security
- Upgraded GitHub Actions CI (`.github/workflows/ci.yml`) with caching, **>= 85%** Python coverage gate (**~94%** actual), `sam validate --lint`, `pip-audit`, `npm audit`, and `.github/dependabot.yml`.
- Added branch-pinned GitHub OIDC deployment workflow (`.github/workflows/deploy.yml` & `docs/deploy-oidc.md`) with zero static AWS keys.
- Implemented PII-safe JSON structured logging across all 5 Lambdas (`common/logging.py`), 14-day CloudWatch Log retention, Logs Insights queries (`docs/runbook.md`), 4-widget `WaitLessDashboard`, and 5 SNS alarms.
- Added route throttling on `POST /queues/{queueId}/tokens`, CloudFront security response headers, DynamoDB PITR on `QueuesTable`, security checklist + threat model (`docs/security.md`), and SLO targets (`docs/slo.md`).

### Phase 8 — Analytics Dashboard
- Added pure Python analytics (`domain/analytics.py`: wait/service avg, median, p90, no-show rate, timezone-aware peak hours) and `GET /queues/{queueId}/analytics?days=7` querying per-day DynamoDB partitions with 30s memo cache.
- Built deterministic synthetic history generator (`scripts/seed_history.py`, marked `[DEMO DATA]`), Recharts analytics UI (`QueueAnalyticsPage.jsx`) with accessible HTML tables, and PII-free browser CSV export.

### Phase 7 — Notifications, QR Poster & Automation
- Added browser turn alerts (`useTurnAlerts`: user-triggered permission, chime, vibration, banner fallback).
- Wired `TokensTable` DynamoDB Streams -> idempotent `NotifierFunction` -> SES templates (no tracking pixels) + SQS DLQ.
- Built printable A4 QR Poster page (`QueuePosterPage.jsx`) and EventBridge Scheduler (`rate(1 minute)`) `SweeperFunction` for conditional no-show auto-skips, plus `docs/privacy.md`.

### Phase 6 — Real-Time Updates (WebSocket)
- Added API Gateway WebSocket API (`WaitLessWebSocketApi`), `ConnectionsTable` with `queue-index` GSI and 2-hour TTL, `WebSocketBroadcaster` with `GoneException` cleanup, and `RealtimeClient` with 30s pings, backoff reconnects, and polling fallback.

### Phase 5 — Cloud Infrastructure Blueprint (Option A, ADR 004)
- Created `infra/template.yaml` (DynamoDB, HTTP API, Cognito User Pool, S3 + CloudFront OAC), `scripts/smoke_test.py`, `scripts/deploy-frontend.mjs`, Cognito guide (`docs/cognito-setup.md`), and `ADR 004`.

### Phases 0–4 — Foundation, Core Engine, API, Visitor & Staff Apps
- Established monorepo tooling, CI skeleton, pure Python domain state machine, rolling-median ETA (`ADR 002`), `InMemoryRepository` + `DynamoRepository` (`moto` verified), HTTP handlers + `dev_server.py`, React visitor app, Cognito-ready staff control panel, and public high-contrast TV display board.
