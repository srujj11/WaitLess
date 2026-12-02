# Phase 0 — Foundation (Explained Simply)

## The one-line summary
Before writing any WaitLess features, we set up a clean workspace, Git history, tools, tests, and automatic checks so nothing breaks as the project grows.

## Part 0.1 — Check the machine and the Git identity
### What we built (in simple words)
Think of starting a house build: before laying bricks, you check that your tools work and sign your name on the blueprint. We checked that Git, Python 3.14, Node 24, and npm are installed on the computer, connected our local folder to GitHub (`srujj11/WaitLess`), and set the repo-local author name (`srujj11`) and email (`kotabagisrujana@gmail.com`). We also stored all 12 phase guide files inside `docs/` so the whole plan lives in version control.

### How it works, step by step
1. `git init -b main` creates a local Git notebook starting on the `main` branch.
2. `git remote add origin ...` links that local notebook to the GitHub repository online.
3. `git config user.name` and `git config user.email` tag every commit with your GitHub identity so GitHub credits your account.
4. `git push -u origin main` uploads the build-plan commit to GitHub.

### Words you should know
- **Repository (repo)** — a project folder whose full change history is tracked by Git.
- **Commit** — a saved snapshot of your files at a moment in time, with a short message explaining what changed.
- **Push** — sending your saved local commits up to GitHub.

### Where to find it in the code
- `docs/00_MASTER.md` through `docs/11_PHASE_10_POLISH_AND_PORTFOLIO.md` — the build plan and rules for every phase.

## Part 0.2 — Repo skeleton and project tracking
### What we built (in simple words)
We created the basic folders and house-rules files for the repository—like putting labelled folders in an empty filing cabinet before filling them with papers. We added a `.gitignore` so temporary files and passwords never accidentally get uploaded to GitHub, an `.editorconfig` so spacing stays tidy, an MIT `LICENSE`, a starter `README.md`, and `PROGRESS.md` to track every Part from Phase 0 to Phase 10.

### How it works, step by step
1. `.gitignore` tells Git which files to skip (like `.venv/`, `node_modules/`, and `.env` secret files).
2. `.editorconfig` tells code editors to use consistent UTF-8 encoding and indentation (4 spaces for Python, 2 spaces for JS/JSON/YAML).
3. Empty folders get a tiny `.gitkeep` file because Git ignores completely empty directories.
4. `PROGRESS.md` lists every Part across Phases 0–10 so anyone opening the repo immediately sees what is done and what is next.

### Words you should know
- **`.gitignore`** — a blocklist telling Git which local or secret files must never be committed.
- **License (`MIT`)** — a short legal note explaining how others are allowed to view or reuse your code.

### Where to find it in the code
- `.gitignore` — ignored temporary, build, and secret files.
- `.editorconfig` — consistent formatting rules.
- `LICENSE` — MIT License for Srujana.
- `PROGRESS.md` — live checklist of all phases and parts.
- `README.md` — starter project introduction.

## Part 0.3 — Backend scaffold
### What we built (in simple words)
Think of setting up a clean kitchen before cooking: we organized separate drawers for business rules (`domain`), storage (`repositories`), web entry points (`handlers`), and shared tools (`common`). We also added a tiny `get_version()` function and a matching test, plus a code checker (`ruff`) and a test runner (`pytest`), all inside an isolated Python virtual environment.

### How it works, step by step
1. `backend/pyproject.toml` tells `pytest` to look inside `src/` and configures `ruff` linting rules.
2. `backend/requirements-dev.txt` lists the Python libraries needed for local development and testing (`pytest`, `ruff`, `moto[dynamodb]`, `boto3`, `tzdata`).
3. Creating `backend/.venv` keeps WaitLess's Python packages separate from the rest of the computer.
4. Running `python -m ruff check .` checks code style, and `python -m pytest` verifies `get_version()` returns `"0.1.0"`.

### Words you should know
- **Virtual environment (`.venv`)** — a private box of Python packages for one project so different projects never clash.
- **Linter (`ruff`)** — an automatic proofreader that catches style mistakes, unused imports, and common bugs.
- **Unit test (`pytest`)** — a small automated check that proves a function behaves as expected.

### Where to find it in the code
- `backend/pyproject.toml` — backend metadata, `pytest`, and `ruff` configuration.
- `backend/requirements-dev.txt` — development dependencies.
- `backend/src/waitless/common/version.py` — `get_version()` helper.
- `backend/tests/test_version.py` — first passing backend test.

## Part 0.4 — Frontend scaffold
### What we built (in simple words)
If the backend is the kitchen, the frontend is the dining room visitors and staff actually see in their browser. We created a React 18 app powered by Vite with page routing (`/` for Home and `*` for NotFound), shared design colors and spacing (`tokens.css`), a `.env.example` file showing where the backend URL lives, and an automated browser-like test using Vitest.

### How it works, step by step
1. `frontend/index.html` loads `src/main.jsx`, which wraps `<App />` in `<BrowserRouter>`.
2. `App.jsx` uses React Router to show `<Home />` for `/` and `<NotFound />` for any unknown URL, inside a shared `<Layout />` shell.
3. `src/styles/tokens.css` defines CSS variables (colors, spacing, font sizes) so the whole app looks consistent.
4. `npm run lint` checks JavaScript/React rules with ESLint, `npm test` runs Vitest in a simulated browser (`jsdom`), and `npm run build` bundles everything into `dist/`.

### Words you should know
- **Vite** — a fast build tool that runs a live-reloading local dev server and bundles frontend files for production.
- **React Router** — a library that switches which screen renders based on the URL without reloading the whole page.
- **Vitest + Testing Library** — tools that render React components in memory (`jsdom`) and check what a real user would see on screen.

### Where to find it in the code
- `frontend/package.json` — frontend dependencies and scripts (`dev`, `build`, `test`, `lint`).
- `frontend/src/App.jsx` — route definitions (`/` and `*`).
- `frontend/src/components/Layout.jsx` — shared page header and container.
- `frontend/src/styles/tokens.css` & `frontend/src/styles/global.css` — CSS variables and base layout styles.
- `frontend/src/pages/Home.test.jsx` — test verifying `Home` renders properly.

## Part 0.5 — Easy commands for everything
### What we built (in simple words)
Instead of remembering long folder paths and different commands for Python and JavaScript, we created a single remote control at the root of the project (`package.json` + `scripts/backend.mjs`). Now one command—`npm run check`—checks both backend and frontend code style, runs all tests, and builds the frontend bundle on both Windows and macOS/Linux.

### How it works, step by step
1. `package.json` at the repo root defines friendly scripts (`lint`, `test`, `check`, `dev:frontend`, `dev:backend`).
2. `scripts/backend.mjs` looks for `backend/.venv/Scripts/python.exe` (Windows) or `backend/.venv/bin/python` (macOS/Linux), and falls back to the system `python` in CI.
3. Running `npm run check` executes `ruff`, `eslint`, `pytest`, `vitest`, and `vite build` in order, stopping immediately if anything fails.

### Words you should know
- **Monorepo** — storing both backend and frontend in one Git repository so changes stay in sync.
- **Script runner (`npm run ...`)** — a shortcut command defined in `package.json` that works the same across operating systems.

### Where to find it in the code
- `package.json` — root shortcut commands.
- `scripts/backend.mjs` — cross-platform Python runner helper.
- `README.md` — "Quick start" guide showing all root commands.

## Part 0.6 — CI skeleton (GitHub Actions)
### What we built (in simple words)
Even careful developers forget to run tests before pushing. Continuous Integration (CI) is like an automatic security guard at GitHub's door: every time we push code or open a pull request, GitHub spins up a fresh computer, installs our Python and Node packages, and runs `ruff`, `pytest`, `eslint`, `vitest`, and `vite build`. We also added a status badge to `README.md` so visitors can see at a glance whether checks are passing.

### How it works, step by step
1. `.github/workflows/ci.yml` triggers on every `push` or `pull_request` targeting `main`.
2. The `backend` job sets up Python 3.12, installs `backend/requirements-dev.txt`, and runs `ruff check .` and `pytest`.
3. The `frontend` job sets up Node 20, installs exact versions with `npm ci`, and runs `npm run lint`, `npm test`, and `npm run build`.
4. If either job fails, GitHub marks the commit red so broken code is caught immediately.

### Words you should know
- **Continuous Integration (CI)** — automatically checking and testing every code change in a clean environment on every push.
- **`npm ci`** — "clean install" that installs the exact package versions recorded in `package-lock.json` so builds are repeatable.

### Where to find it in the code
- `.github/workflows/ci.yml` — GitHub Actions workflow definition.
- `README.md` — CI status badge at the top of the file.
