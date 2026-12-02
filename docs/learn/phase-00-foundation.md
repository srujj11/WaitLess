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
