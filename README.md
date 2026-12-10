# WaitLess

[![CI](https://github.com/srujj11/WaitLess/actions/workflows/ci.yml/badge.svg)](https://github.com/srujj11/WaitLess/actions/workflows/ci.yml)
[![Version](https://img.shields.io/badge/release-v1.0.0-0f766e.svg)](CHANGELOG.md)

**Skip the physical line.** WaitLess is a serverless Virtual Queue & Token System for clinics, service counters, and waiting rooms—built with Python 3.12, React 18, DynamoDB, API Gateway (HTTP + WebSocket), Cognito, SES, EventBridge, and AWS SAM.

> **Deployment Note ([ADR 004](docs/decisions/004-local-first-no-aws-deferral.md)):** All 10 build phases, SAM infrastructure templates, local dev stack, GitHub Actions CI/OIDC CD workflows, and unit/`moto` integration suites are complete and verified locally. Live AWS deployment and cloud billing metrics remain pending until an active AWS account is connected.

---

## The Problem
Crowded clinic waiting rooms force patients to stand near a reception desk just to avoid missing their name. Reception staff juggle noisy paper registers without reliable wait-time estimates or clean metrics, and simple manual queues have no automatic handling when a called visitor never arrives. Meanwhile, full enterprise hospital SaaS platforms are expensive and require app downloads that walk-in visitors ignore.

## The Solution
WaitLess replaces the paper register with an instant **QR-to-web** digital ticket: scan a printed poster, type your name, get a numbered ticket (`A-004`), and wait anywhere while watching your live queue position, estimated wait, and turn alerts update in real time.

## Features
- **Visitor Web App (No Login Required):** Scan QR / open `/q/:queueId`, join idempotently (`Idempotency-Key`), watch live token position and rolling-median ETA, toggle browser turn alerts (sound + vibration + Notification API), or cancel with two-step confirmation.
- **Staff Dashboard & Control Panel (Cognito JWT Auth):** Create/edit/pause/close queues, **Call next** (priority-first ordering, `Alt+N` keyboard shortcut), Start serving, Complete, Skip, Recall, and view today's live summary strip.
- **TV Display Board (`/board/:queueId`):** High-contrast waiting-room view displaying `NOW SERVING` and upcoming token codes—never exposing visitor names or emails—with optional opt-in audio chime.
- **Real-Time Updates + Polling Fallback:** API Gateway WebSocket broadcasts (`queue_updated`) with automatic 30s heartbeats, exponential backoff + jitter reconnects, stale connection (`GoneException`) cleanup, and visibility-aware HTTP polling fallback.
- **Printable A4 QR Posters:** Staff generate high-contrast A4/A5 posters (`/staff/queues/:queueId/poster`) with direct PNG download and print CSS.
- **Event-Driven Notifications & No-Show Automation:** DynamoDB Streams trigger an idempotent SES notifier Lambda (text + HTML emails, zero tracking pixels, SQS DLQ), while EventBridge Scheduler checks open queues every minute to auto-skip past-grace tokens.
- **Analytics Dashboard & PII-Free CSV Export:** Multi-day metrics (average & p90 wait/service times, no-show rate, timezone-aware hourly peaks) powered by partition-keyed `queueDay` queries, Recharts visualizations with accessible HTML tables, and clean CSV export excluding names/emails.

## Architecture

```mermaid
flowchart LR
  Visitor[Visitor phone] --> CF[CloudFront + S3<br/>React SPA + Security Headers]
  Staff[Staff dashboard] --> CF
  Board[TV display board] --> CF
  Visitor -->|HTTPS + Throttle| API[API Gateway<br/>HTTP API v2]
  Staff -->|HTTPS + Cognito JWT| API
  Visitor -.->|WSS| WS[API Gateway<br/>WebSocket API]
  Cognito[Amazon Cognito] -.->|Verifies JWT| API
  API --> L1[Lambda: public / staff]
  WS --> L2[Lambda: realtime]
  L1 --> DB[(DynamoDB<br/>4 tables)]
  L2 --> DB
  L1 -->|queue_updated push| WS
  DB -->|Streams| L3[Lambda: notifier] --> SES[Amazon SES]
  L3 -.->|On failure| DLQ[SQS DLQ]
  EB[EventBridge rate 1m] --> L4[Lambda: sweeper] --> DB
  L1 & L2 & L3 & L4 --> CW[CloudWatch Logs + Dashboard + 5 Alarms]
```

**How a request flows:** When a visitor joins via CloudFront -> HTTP API Gateway -> `PublicApiFunction`, the pure-Python `QueueService` validates the request, allocates a sequential daily token number atomically from `CountersTable`, writes to `TokensTable` (`PAY_PER_REQUEST`), pushes a zero-PII `{"type":"queue_updated"}` notification over WebSocket connections, and updates every open visitor/staff/board view in real time.

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Backend** | Python 3.12, pure domain core (`domain/`), Lambda adapters (`handlers/`), `ruff`, `pytest`, `moto` |
| **Frontend** | React 18, Vite, React Router v6, `recharts`, `qrcode.react`, Vitest, Testing Library, ESLint |
| **Database** | Amazon DynamoDB (4 on-demand tables: `Queues`, `Tokens`, `Counters`, `Connections`, GSIs + TTL + PITR) |
| **Cloud & IaC** | AWS SAM (`infra/template.yaml`), API Gateway (HTTP + WebSocket), Cognito, SES, SQS, EventBridge Scheduler, S3 + CloudFront OAC |
| **CI/CD & Observability** | GitHub Actions (`ci.yml` + OIDC `deploy.yml`), Dependabot, structured JSON logging, CloudWatch Dashboard & SNS alarms |

## Screenshots / Demo Captures
Capture visual walkthrough screenshots or a short screen recording into `docs/images/` (suggested shots listed in [docs/demo-script.md](docs/demo-script.md)):
- `docs/images/visitor-token.png` — Live visitor ticket (`[CAPTURE LOCALLY OR AFTER DEPLOY]`)
- `docs/images/staff-control-panel.png` — Staff live control panel (`[CAPTURE LOCALLY OR AFTER DEPLOY]`)
- `docs/images/display-board.png` — High-contrast waiting-room TV board (`[CAPTURE LOCALLY OR AFTER DEPLOY]`)
- `docs/images/analytics-dashboard.png` — Multi-day analytics with `[DEMO DATA]` (`[CAPTURE LOCALLY OR AFTER DEPLOY]`)

## Run Locally in 5 Commands

```powershell
# 1. Create Python venv & install backend tools
cd backend; python -m venv .venv; .\.venv\Scripts\pip install -r requirements-dev.txt; cd ..

# 2. Install frontend dependencies
npm --prefix frontend install

# 3. Run full test + lint + build suite (136 backend tests @ ~94% coverage, 45 frontend tests)
npm run check

# 4. Start backend dev server with demo clinic + 7-day synthetic [DEMO DATA] analytics
node scripts/backend.mjs dev_server.py --seed --seed-history

# 5. Start React frontend (http://localhost:5173)
npm run dev:frontend
```

## Deploy to AWS
1. Follow [docs/deploy-oidc.md](docs/deploy-oidc.md) to configure AWS GitHub OIDC (`AWS_DEPLOY_ROLE_ARN` repo variable — zero long-lived access keys).
2. Run `sam build --template-file infra/template.yaml && sam deploy --guided` (or push to `main` once OIDC is configured).
3. Create your initial staff user in Cognito ([docs/cognito-setup.md](docs/cognito-setup.md)) and verify sender identity in SES (`ap-south-1`).
4. Run `python scripts/smoke_test.py --api-url <ApiUrl> --queue-id <queueId>` to verify live health. See [docs/teardown.md](docs/teardown.md) for zero-cost cleanup.

## Folder Structure
```text
WaitLess/
├── .github/                 # CI (ci.yml), OIDC deploy (deploy.yml), Dependabot
├── backend/
│   ├── dev_server.py        # Stdlib HTTP dev server bridging handlers cleanly
│   ├── src/waitless/
│   │   ├── domain/          # Pure Python rules, ETA, analytics, state machine (0 AWS imports)
│   │   ├── repositories/    # QueueRepository + ConnectionRepository (memory & DynamoDB)
│   │   ├── handlers/        # Lambda adapters (public, staff, realtime, notifier, sweeper)
│   │   └── common/          # Auth, JSON logging, http toolkit, broadcaster, wiring
│   └── tests/               # 136 pytest unit & moto integration tests
├── frontend/
│   ├── src/
│   │   ├── pages/           # Visitor, Staff, TV Board, QR Poster & Analytics views
│   │   ├── hooks/           # Adaptive polling + WebSocket + browser turn alerts
│   │   ├── realtime/        # RealtimeClient (ping + jittered backoff)
│   │   └── utils/           # Analytics transforms, CSV export, storage helpers
├── infra/template.yaml      # Single-file AWS SAM blueprint
├── scripts/                 # smoke_test.py, seed_history.py, reset_demo.py, realtime_load_test.py
└── docs/                    # Architecture, 7 ADRs, privacy, security, SLOs, runbook, 11 learn guides
```

## Testing & Quality
```powershell
npm run check          # ruff + 136 pytest tests + eslint + 45 vitest tests + vite build
```
- Backend coverage gate enforced in CI: **>= 85%** (measured locally: **93.85%** across 1,381 statements).
- Cloud infrastructure validated against SAM schema assertions (`test_sam_template.py`) and `moto` DynamoDB mocks.

## Cost Note
Designed to stay within **$0/month locally** and target **AWS Free Tier** limits (`ap-south-1`) for student demos:
- **Zero idle EC2/NAT/RDS charges:** uses DynamoDB `PAY_PER_REQUEST`, HTTP/WebSocket API Gateway (pay-per-request), Lambda, S3 + CloudFront, EventBridge Scheduler (1/min ≈ 43.8k/mo inside 14M free tier), and 14-day CloudWatch Log retention.
- Live AWS Cost Explorer figures are not yet measured (`[PENDING AWS DEPLOYMENT]`).

## What I Learned
- Keeping domain rules pure (`InMemoryRepository` + `FakeClock`) makes state machines, ETA calculations, and analytics deterministic and fast to test before touching cloud SDKs.
- Designing DynamoDB partition keys (`queueDay = queueId#YYYY-MM-DD`) and GSIs (`owner-index`, `status-index`, `tokenId-index`, `queue-index`) upfront eliminates expensive full-table Scans across both live queries and analytics.
- Production readiness means designing resilience into the edges: idempotency keys, conditional `expected_status` writes, WebSocket polling fallbacks, PII-free structured logs, OIDC federation, and SQS DLQs.

## Future Improvements
- Multi-staff team roles (receptionist vs doctor/admin per clinic)
- Mobile Web Push (Service Worker VAPID) so alerts wake visitors even with closed browsers
- TRAI DLT / WhatsApp Business messaging for SMS-only walk-in visitors
- Live DynamoDB Stream pre-aggregated counters (`STATS#queueId#YYYY-MM-DD`) for multi-month reporting

## Documentation Index
- Architecture Overview: [docs/architecture/overview.md](docs/architecture/overview.md)
- Architectural Decisions (ADRs): [docs/decisions/README.md](docs/decisions/README.md)
- API Reference: [docs/api.md](docs/api.md)
- Security & Threat Model: [docs/security.md](docs/security.md)
- Privacy & Retention: [docs/privacy.md](docs/privacy.md)
- SLO Targets & Reliability: [docs/slo.md](docs/slo.md)
- Operations Runbook & Teardown: [docs/runbook.md](docs/runbook.md) · [docs/teardown.md](docs/teardown.md)
- Portfolio Interview Kit: [docs/INTERVIEW_GUIDE.md](docs/INTERVIEW_GUIDE.md) · [docs/resume-pack.md](docs/resume-pack.md) · [docs/demo-script.md](docs/demo-script.md)
