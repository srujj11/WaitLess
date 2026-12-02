# Phase 0 â€” Foundation

**Goal:** A clean, professional repo with backend and frontend scaffolds, working tests, and a CI pipeline. No product features yet.
**You (the Owner) will learn:** Git workflow, project structure, virtual environments, linting, testing, CI.
**Needs AWS?** No.
**Explanation file to maintain:** `docs/learn/phase-00-foundation.md` (see Master Section 8).

> Follow the per-part loop from `00_MASTER.md` (build â†’ test â†’ commit â†’ push â†’ docs commit â†’ push â†’ Part Report).

---

## Part 0.1 â€” Check the machine and the Git identity

**Build / do:**
- Confirm the folder is a Git repo with a remote `origin` pointing to the Owner's GitHub repo, and the default branch is `main`. If not â†’ USER ACTION.
- Print versions of: `git`, `python` (need 3.12+), `node` (need 20+), `npm`. Optional for later: `aws`, `sam`, `docker`. Tell the Owner what is missing and how to install it.
- Check `git config user.name` and `git config user.email`. **Ask the Owner to confirm the email matches their GitHub account** (or use their GitHub `noreply` email). Explain simply: "Otherwise your green squares won't show up."
- Make sure the `docs/` folder (these md files) is inside the repo.

**Done when:** `git remote -v` shows origin, versions are fine, identity confirmed.
**Commit:** `docs: add WaitLess build plan`

## Part 0.2 â€” Repo skeleton and project tracking

**Build:**
- `README.md` (short stub: name, one-line pitch, "work in progress").
- `.gitignore` (Python, Node, `.env`, `.aws-sam/`, IDE folders, OS files), `.editorconfig`, `LICENSE` (MIT, Owner's name).
- `PROGRESS.md` using the template in Master Section 13, listing **every Part of every phase** as unchecked boxes (read the phase files to build the list).
- Empty folder structure with `.gitkeep` where needed: `docs/learn`, `docs/architecture`, `docs/decisions`, `scripts`, `infra`.

**Done when:** structure matches Master Section 11 (only the folders needed so far).
**Commits:** `chore: add repo skeleton and gitignore` â†’ `docs: add PROGRESS tracker`

## Part 0.3 â€” Backend scaffold

**Build:**
- `backend/` with `src/WaitLess/` package (`domain/`, `repositories/`, `handlers/`, `common/` each with `__init__.py`).
- `pyproject.toml` (package metadata, `ruff` config, `pytest` config with `pythonpath = src`), `requirements-dev.txt` (`pytest`, `ruff`, `moto[dynamodb]`, `boto3`, `tzdata`).
- A virtual environment instructions block in the README (Windows + macOS/Linux commands).
- One real, tiny function + test (e.g. `common/version.py` returning the app version) so `pytest` and `ruff` both pass.

**Done when:** `cd backend && python -m pytest` and `python -m ruff check .` are green.
**Commit:** `chore(backend): scaffold python package with pytest and ruff`

## Part 0.4 â€” Frontend scaffold

**Build:**
- `frontend/` created with Vite (React, JavaScript). Add `react-router-dom`, `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, `jsdom`, `eslint`.
- Folders: `src/api`, `src/auth`, `src/components`, `src/hooks`, `src/pages`, `src/styles`.
- Router with 2 placeholder pages (`Home`, `NotFound`), a base layout, and global CSS variables file (colors, spacing, font sizes).
- `.env.example` with `VITE_API_URL=http://localhost:8000`.
- One test that renders `Home`.

**Done when:** `npm run dev` shows the page; `npm test` and `npm run build` and `npm run lint` pass.
**Commit:** `chore(frontend): scaffold vite react app with router and vitest`

## Part 0.5 â€” Easy commands for everything

**Build:**
- Root `package.json` (or small `scripts/` folder) with commands that work on Windows and Unix: `test:backend`, `test:frontend`, `lint`, `dev:frontend`, `dev:backend` (placeholder for now), `check` (runs everything).
- Document them in the README "Quick start" section.

**Done when:** `npm run check` from the repo root runs all tests and linters and passes.
**Commit:** `chore: add root scripts for test, lint and dev`

## Part 0.6 â€” CI skeleton (GitHub Actions)

**Build:**
- `.github/workflows/ci.yml`: on push and pull request â†’ set up Python 3.12 â†’ install dev deps â†’ ruff + pytest; set up Node 20 â†’ `npm ci` â†’ lint + test + build.
- Add a CI status badge to the README.

**Done when:** the workflow runs green on GitHub. If it fails, fix it before moving on.
**Commit:** `ci: run backend and frontend checks on every push`

## Part 0.7 â€” Architecture note and first explanation

**Build:**
- `docs/decisions/001-tech-stack.md` (ADR): why serverless AWS, Python, React, DynamoDB (compare briefly with the Owner's earlier PHP + MySQL project "Rent It").
- `docs/architecture/overview.md` with the Mermaid diagram from the Master file.
- Complete `docs/learn/phase-00-foundation.md` (all parts + interview Q&A).
- Update `README.md` with the project vision and planned features list.

**Done when:** docs render correctly on GitHub (Mermaid diagram shows).
**Commits:** `docs: add ADR for tech stack choice` â†’ `docs: add phase 0 explained notes and architecture overview`

---

## Phase 0 wrap-up
- CI badge is green, `npm run check` is green, `PROGRESS.md` is up to date.
- Tag `phase-0-complete`, push tags, post the Phase Report, stop.

## Seed interview questions (answer all in the explanation file, then add more)
1. What is Git, and what is the difference between `commit` and `push`?
2. What is a `.gitignore` and why must secrets never be committed?
3. What does CI mean? What does our GitHub Action do?
4. Why did we use a virtual environment for Python?
5. What is the difference between `package.json` and `requirements-dev.txt`?
6. Why do we write tests from day one, even for tiny functions?
7. What are Conventional Commits and why use them?
8. Why one repo for both frontend and backend (monorepo)? What are the downsides?
9. Why did you choose serverless/AWS instead of a PHP + MySQL server like in your earlier project?
10. What is an ADR (Architecture Decision Record) and why write one?
