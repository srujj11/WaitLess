# WaitLess

Cloud-based Virtual Queue & Token System for clinics, hospitals, banks, and government offices.

> Status: Work in progress (Phase 0 — Foundation).

## Backend setup (Python virtual environment)

Create and activate a virtual environment inside `backend/`:

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

**macOS / Linux:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

Run backend checks:
```powershell
python -m ruff check .
python -m pytest
```
