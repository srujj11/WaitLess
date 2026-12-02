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

## Part 0.7 — Architecture note and first explanation
### What we built (in simple words)
Before writing queue features, we drew the blueprint of the whole house and wrote down *why* we picked our building materials. We added an Architecture Decision Record (`001-tech-stack.md`) explaining why WaitLess uses serverless AWS + Python + React + DynamoDB instead of an always-on PHP + MySQL server, created `docs/architecture/overview.md` with our Mermaid system map, and updated `README.md` with the project vision.

### How it works, step by step
1. `docs/decisions/001-tech-stack.md` records the options we considered, our decision, and what we gained vs. gave up.
2. `docs/architecture/overview.md` shows how Visitor phones, Staff dashboards, and TV boards connect through CloudFront, API Gateway, Lambda, DynamoDB, Cognito, SES, and EventBridge.
3. `README.md` summarizes the WaitLess vision and how to install and test the project locally.

### Words you should know
- **ADR (Architecture Decision Record)** — a short note explaining *why* a team chose one technical option over another, including the trade-offs.
- **Serverless** — running code on cloud functions (like AWS Lambda) where you don't manage an operating system and pay only when requests happen.

### Where to find it in the code
- `docs/decisions/001-tech-stack.md` — why we picked this stack.
- `docs/architecture/overview.md` — system architecture diagram and overview.
- `README.md` — project vision, quick start, and setup guide.

---

## Interview questions & simple answers

### Q1. What is Git, and what is the difference between `commit` and `push`? *(Concept)*
**Answer:** Git is a version-control system that tracks every change we make to our project files over time. A `commit` saves a snapshot locally on our own computer with a message (like `chore(backend): scaffold python package`), while `push` uploads our local commits to the remote repository on GitHub (`origin/main`) so others and GitHub Actions can see them.

### Q2. What is a `.gitignore` and why must secrets never be committed? *(Concept)*
**Answer:** A `.gitignore` file lists files and folders (like `backend/.venv/`, `frontend/node_modules/`, and `.env`) that Git should never track. We must never commit secrets like passwords or AWS keys because Git remembers every old snapshot forever—even if you delete a key in a later commit, anyone who reads the repo history can still steal it.

### Q3. What does CI mean? What does our GitHub Action do? *(About our project)*
**Answer:** CI stands for Continuous Integration—automatically checking every new commit in a clean environment so bugs don't slip in silently. In WaitLess, `.github/workflows/ci.yml` runs two jobs on every push or pull request to `main`: a Python 3.12 job that runs `ruff check .` and `pytest`, and a Node 20 job that runs `npm ci`, `npm run lint`, `npm test`, and `npm run build`.

### Q4. Why did we use a virtual environment for Python? *(Concept)*
**Answer:** A virtual environment (`backend/.venv`) gives WaitLess its own private folder of Python libraries (`pytest`, `ruff`, `tzdata`, etc.). That stops WaitLess's packages from clashing with other Python projects on the same Windows computer and keeps our dependencies clean and repeatable.

### Q5. What is the difference between `package.json` and `requirements-dev.txt`? *(About our project)*
**Answer:** `requirements-dev.txt` lists Python packages needed for developing and testing our backend (`pytest`, `ruff`, `moto[dynamodb]`, `boto3`, `tzdata`). WaitLess actually has two `package.json` files: `frontend/package.json` lists JavaScript libraries like React, Vite, and Vitest, while the root `package.json` gives us one-line commands (`npm run check`) to run both backend and frontend tasks together.

### Q6. Why do we write tests from day one, even for tiny functions? *(About our project)*
**Answer:** Writing `test_version.py` and `Home.test.jsx` on day one proves that `pytest`, `Vitest`, `jsdom`, and our GitHub Actions CI pipeline are wired correctly before any real complexity arrives. Once real queue rules are added in Phase 1, we already have a working safety net.

### Q7. What are Conventional Commits and why use them? *(Concept)*
**Answer:** Conventional Commits are short, structured commit messages like `feat(domain): ...`, `chore(backend): ...`, `ci: ...`, or `docs: ...`. They keep our Git history easy to scan in an interview and tell anyone reading the log whether a commit added a feature, fixed a bug, updated docs, or changed CI.

### Q8. Why one repo for both frontend and backend (monorepo)? What are the downsides? *(About our project)*
**Answer:** Putting `backend/`, `frontend/`, `infra/`, and `docs/` in one repo lets a single commit or pull request update an API change and the UI that calls it together, and one `npm run check` checks everything. The downside is that as a team grows, one repo can get large and CI might re-run unrelated jobs unless filtered by path.

### Q9. Why did you choose serverless/AWS instead of a PHP + MySQL server like in a traditional setup? *(What if / scenario)*
**Answer:** A clinic queue is busy in the morning and completely idle at night. With AWS Lambda and DynamoDB on-demand, WaitLess scales automatically during peak hours and costs nothing while idle, whereas an always-on server needs OS maintenance and charges even when nobody is using it. The trade-off is giving up SQL joins and having to design DynamoDB access patterns carefully upfront.

### Q10. What is an ADR (Architecture Decision Record) and why write one? *(Concept)*
**Answer:** An ADR is a short Markdown note—like our `docs/decisions/001-tech-stack.md`—that captures the context, options considered, final choice, and trade-offs of an important technical decision. Months later in an interview, it reminds you *why* you chose React/JavaScript/Lambda/DynamoDB instead of guessing.

### Q11. What happens if a developer pushes broken code without running `npm run check` locally? *(What if / scenario)*
**Answer:** Because `.github/workflows/ci.yml` runs `ruff`, `pytest`, `eslint`, `vitest`, and `vite build` on every push to `main`, GitHub Actions immediately flags the commit as failed so we catch and fix the issue before building more phases on top of broken code.

### Q12. Why did we keep `domain/` separate inside `backend/src/waitless/domain/`? *(About our project)*
**Answer:** Keeping `domain/` pure Python with zero AWS or HTTP imports means all core queue rules (tokens, priorities, ETA) can be tested in milliseconds without any cloud account, and can later be plugged into AWS Lambda or a local dev server without rewriting business logic.

---

## 30-second pitch for this phase
> "In Phase 0, I set up WaitLess as a clean monorepo with separate `backend/` (Python 3.12, `pytest`, `ruff`) and `frontend/` (React 18, Vite, React Router, ESLint, Vitest) workspaces. I added cross-platform root scripts (`npm run check`) and a GitHub Actions CI pipeline that automatically lints, tests, and builds both stacks on every push, and documented our serverless AWS tech-stack trade-offs in an ADR."
