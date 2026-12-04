# WaitLess Interview Demo Script

Use this guide when demonstrating WaitLess to an interviewer or recruiter (either live locally via `dev_server.py` or on a deployed AWS stack).

## Pre-Demo Checklist
1. Laptop plugged in; run tests once before the call (`npm run check`) to be certain nothing is broken.
2. Start local servers if demoing offline:
   - Terminal 1: `node scripts/backend.mjs dev_server.py --seed --seed-history`
   - Terminal 2: `npm run dev:frontend`
3. Open 3 clean browser tabs/windows:
   - **Tab 1 (TV Board):** `http://localhost:5173/board/demo-clinic`
   - **Tab 2 (Staff Control Panel):** Sign in at `/staff/login` (use `dev-staff-1`), open `/staff/queues/demo-clinic`
   - **Tab 3 (Visitor Phone View):** Open `/q/demo-clinic` (narrow mobile viewport if sharing screen)
4. Have `infra/template.yaml` and `.github/workflows/` ready in your editor in case asked about cloud deployment.

---

## 2-Minute Interview Version (Fast & Focused)
1. **The Problem (15s):**
   > *"In busy Indian clinics, patients wait near a paper desk just to hear their name. WaitLess replaces that with a QR code and serverless queue."*
2. **Visitor Joins (30s):**
   - On **Tab 3**, join `/q/demo-clinic` as `"Meera"`, priority unchecked. Show instant ticket (`A-004`), position, rolling-median ETA, and click **Alert me** (explaining permission is only asked on user click).
3. **Priority + Staff Action + Privacy (45s):**
   - Switch to **Tab 2 (Staff)** and point out `Dev (Senior)` (`A-003`) jumped ahead in the waiting list automatically because of priority ordering. Click **Call next** (`Alt+N`).
   - Show **Tab 1 (TV Board)** updating `NOW SERVING: A-003` with **zero visitor names** exposed, and show **QR Poster** (`/staff/queues/demo-clinic/poster`) for wall printing.
4. **Analytics `[DEMO DATA]` + Wrap (30s):**
   - Open `/staff/queues/demo-analytics/analytics` (seeded via `seed_history.py`, explicitly labeled **SYNTHETIC DEMO DATA**), point out **p90 wait** vs average wait, peak rush hours, and **Download CSV** (no emails exported).

---

## 5-Minute Deep-Dive Version
Run all steps from the 2-minute script, then expand on engineering choices:
1. **Race Conditions & Idempotency (45s):** Show in `backend/src/waitless/repositories/dynamodb.py` how `CountersTable` uses atomic `ADD lastNumber :one` and `save_token` uses `ConditionExpression="#st = :expected"` so two staff clicking **Call next** at once never call the same patient.
2. **Real-Time Architecture & Fallback (45s):** Explain `WaitLessWebSocketApi` + `waitless-connections` 2-hour TTL + `GoneException` cleanup, and show `useQueueRealtime` falling back seamlessly from `● Live` to `○ Polling` when offline or unconfigured.
3. **Automation & Cost Control (45s):** Show `NotifierFunction` listening to `TokensTable` DynamoDB Streams (idempotent `try_claim_notification` flags + SQS DLQ) and `SweeperFunction` running every 1 minute via EventBridge Scheduler (querying `status-index` for `OPEN` queues only—never a full table Scan).
4. **CI/CD & Security (45s):** Open `.github/workflows/ci.yml` (93.85% test coverage gate, `ruff`, `sam validate --lint`), `.github/workflows/deploy.yml` (GitHub OIDC with zero stored AWS keys), and `docs/security.md` (join route throttle + CloudFront headers + threat model).

---

## Backup Plan if Live Internet or Cloud Fails
- **Never panic:** keep `node scripts/backend.mjs dev_server.py --seed --seed-history` + `npm run dev:frontend` running locally—zero internet needed.
- Explain clearly: *"WaitLess is built local-first behind clean repository interfaces (`QueueRepository`), so everything runs identically in memory (`dev_server.py`) and passes `moto` DynamoDB tests locally."*
- Use captured screenshots in `docs/images/` if a browser session freezes.
