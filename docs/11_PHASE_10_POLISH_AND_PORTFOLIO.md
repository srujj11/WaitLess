# Phase 10 â€” Polish & Portfolio

**Goal:** Turn a working project into something a recruiter understands in 60 seconds and an interviewer can't easily stump you on.
**You (the Owner) will learn:** how to present, document and talk about your own work.
**Needs AWS?** Yes (final checks + teardown guide).
**Explanation file to maintain:** `docs/learn/phase-10-polish-and-portfolio.md`

> **Honesty rule for this whole phase:** every number, claim and screenshot must be real. If a metric wasn't measured, don't write it â€” leave a clearly marked placeholder `[MEASURE THIS]` for the Owner. Demo data must be called demo data.

---

## Part 10.1 â€” README that sells the project

**Build:** rewrite `README.md`:
- Title, one-line pitch, live demo link (only if the Owner approved), CI/deploy badges.
- **The problem** (3 sentences), **the solution**, **feature list** (visitor, staff, board, realtime, notifications, QR, analytics).
- **Architecture diagram** (Mermaid, from Master) + a short "how a request flows" paragraph.
- **Tech stack table**, **screenshots/GIF placeholders** (ðŸ‘¤ USER ACTION: the Owner records a short GIF/screen capture of the demo flow and saves it in `docs/images/`; Antigravity lists exactly what to capture).
- **Run locally in 5 commands**, **deploy to AWS in N steps**, **folder structure**, **testing**, **cost note** (real numbers), **what I learned**, **future improvements**.

**Commits:** `docs: rewrite readme with architecture, features and quick start` â†’ `docs: add screenshots and demo gif to readme`

## Part 10.2 â€” Architecture and decisions index

**Build:**
- `docs/architecture/overview.md` final version: component diagram, request flow for "join" and "call next", data model summary, realtime flow, notification flow.
- `docs/decisions/README.md`: index of all ADRs with one line each.
- `docs/limitations.md`: honest list â€” what this system does NOT do (no SMS, no multi-staff per organisation, single region, sandbox email, no payments, etc.) and how each would be addressed.

**Commit:** `docs: finalize architecture overview, adr index and limitations`

## Part 10.3 â€” Demo kit

**Build:**
- `docs/demo-script.md`: a **2-minute** version and a **5-minute** version for interviews, with exact clicks and what to say at each step; a "if the live demo fails" backup plan (local mode + screenshots).
- `scripts/reset_demo.py`: wipes and re-seeds the demo queue (with confirmation, cloud-safe).
- Pre-demo checklist (laptop charged, staff user logged in, phone ready, board open on a second screen).

**Commit:** `docs: add interview demo scripts and demo reset script`

## Part 10.4 â€” Resume pack

**Build:** `docs/resume-pack.md` containing:
- **Resume entry** matching the Owner's existing format (project title, tech line, 3 bullets). Use real measured values only; put `[MEASURE THIS]` where something isn't known. Example shape (do **not** copy numbers blindly):
  ```
  WaitLess â€“ Cloud Virtual Queue & Token System
  AWS (Lambda, API Gateway, DynamoDB, Cognito, S3, CloudFront), Python, React, SAM, GitHub Actions
  â€¢ Built a serverless queue system with live token tracking for visitors and a staff dashboard; WebSocket updates reached [p95 = X ms] across [N] test clients.
  â€¢ Defined all infrastructure as code (AWS SAM) and automated deploys with GitHub Actions + OIDC; added CloudWatch dashboards and [N] alarms.
  â€¢ Implemented [N] REST endpoints with JWT-protected staff routes, atomic token numbering in DynamoDB, [N]% backend test coverage.
  ```
- **Short version** (2 lines) for resumes with little space, **LinkedIn project description**, **GitHub repo description + topics**, and a one-paragraph **"tell me about your project"** spoken answer.
- **STAR stories** (Situation, Task, Action, Result) for 4 real challenges from the build (e.g. race condition on call-next, WebSocket reconnect, CORS/OIDC debugging, cost control). Base them on things that **actually happened** in this repo's history â€” read the commits.

**Commit:** `docs: add resume pack and star stories`

## Part 10.5 â€” The master interview guide

**Build:** `docs/INTERVIEW_GUIDE.md`:
- Combine all Q&As from `docs/learn/phase-*.md` into one organised guide (by topic: Git/CI, Python/backend, DynamoDB, AWS/serverless, React, realtime, security, monitoring).
- Add **20 cross-cutting questions** with simple answers tied to this project, such as:
  - Walk me through your architecture end to end.
  - Why serverless? When would you NOT use it?
  - Why DynamoDB and not MySQL for this? What did you give up?
  - How would this scale to 1 million visitors a day? What breaks first?
  - How much does it cost to run, and how did you keep it low?
  - What was the hardest bug? How did you find it?
  - How do you make sure two staff don't call the same token?
  - How do you secure it? What are the remaining risks?
  - What would you build next?
  - Which parts did AI tools help with, and how did you verify and understand them? (Answer honestly: the Owner used an AI coding agent, reviewed each part, and studied the explanation notes â€” practise saying this confidently.)
- A "1-minute revision sheet" at the top: the 15 most important points to remember.

**Commits:** `docs: compile interview guide from phase notes` â†’ `docs: add cross-cutting interview questions and revision sheet`

## Part 10.6 â€” Release and teardown

**Build / do:**
- Final full check: `npm run check`, CI green, live checklist from Phase 5 passes, smoke test passes.
- `docs/teardown.md`: exact steps to delete everything and stop all costs (`sam delete`, empty and delete the S3 bucket, check CloudWatch log groups, remove OIDC role if desired, verify billing page) â€” plus how to redeploy later in 10 minutes.
- ðŸ‘¤ USER ACTION: decide whether to keep the live demo running (explain the real cost) or tear down and keep screenshots + a recorded demo.
- Add `CHANGELOG.md` summarising each phase.
- Tag `v1.0.0` and create a GitHub Release with notes (use `gh release create` if available, otherwise give the Owner the steps).

**Commits:** `docs: add teardown guide and changelog` â†’ `chore: release v1.0.0`

## Part 10.7 â€” Final explanation and graduation

**Build:** complete `docs/learn/phase-10-polish-and-portfolio.md`. Update `PROGRESS.md` to 100%.
Give the Owner a final message containing: what the project is, the 5 strongest talking points, the 3 weakest spots to be ready for, and a suggested 7-day interview-prep plan using `docs/INTERVIEW_GUIDE.md`.

**Commit:** `docs: add phase 10 notes and mark project complete`

---

## Seed interview questions (for the notes)
1. Give me a 60-second overview of WaitLess.
2. What was the hardest technical problem and how did you solve it?
3. What would you change if this had to serve a hospital chain with 1 million visitors a month?
4. Which design decision are you least sure about, and why?
5. How did you test the project at each layer?
6. How did you keep cloud costs under control?
7. What did you learn that surprised you?
8. How would you add SMS or WhatsApp notifications in India?
9. How would you support multiple staff members per organisation?
10. If a recruiter opens only your README, what should they understand within a minute?
11. How did you use AI tools while building this, and how do you make sure you understand the code?
