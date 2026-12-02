# WaitLess

[![CI](https://github.com/srujj11/WaitLess/actions/workflows/ci.yml/badge.svg)](https://github.com/srujj11/WaitLess/actions/workflows/ci.yml)

**Skip the physical line.** WaitLess is a cloud-based Virtual Queue & Token System for clinics, hospitals, banks, and government offices.

> Status: Work in progress (Phase 0 complete — Foundation ready).

## Vision & Planned Features
- **Visitor web app (no login):** Scan a QR code or open a link, enter your name, get a digital token (e.g. `A-012`), and track live position and estimated wait time from anywhere.
- **Staff dashboard (authenticated):** Create/pause/close queues, call next, start serving, complete, skip no-shows, recall skipped tokens, and generate printable QR posters.
- **TV display board (public, read-only):** High-contrast waiting-room screen showing "Now serving" and upcoming token codes without exposing visitor names.
- **Real-time & automation:** WebSocket live updates with polling fallback, browser turn alerts, SES email notifications via DynamoDB Streams, EventBridge no-show auto-skipper, and wait-time analytics.

## Quick start

From the repository root:

```powershell
# Run all linters, tests, and the frontend production build
npm run check

# Individual commands
npm run test:backend
npm run test:frontend
npm run lint
npm run dev:frontend
npm run dev:backend
```

## Backend setup (Python virtual environment)

Create and activate a virtual environment inside `backend/`:

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

**macOS / Linux:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Frontend setup

```powershell
cd frontend
npm install
```

## Documentation
- Build guides: [docs/](docs/00_MASTER.md)
- Architecture overview: [docs/architecture/overview.md](docs/architecture/overview.md)
- Tech-stack ADR: [docs/decisions/001-tech-stack.md](docs/decisions/001-tech-stack.md)
- Phase 0 explained notes: [docs/learn/phase-00-foundation.md](docs/learn/phase-00-foundation.md)
