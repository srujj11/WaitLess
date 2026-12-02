# WaitLess

[![CI](https://github.com/srujj11/WaitLess/actions/workflows/ci.yml/badge.svg)](https://github.com/srujj11/WaitLess/actions/workflows/ci.yml)

Cloud-based Virtual Queue & Token System for clinics, hospitals, banks, and government offices.

> Status: Work in progress (Phase 0 — Foundation).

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
