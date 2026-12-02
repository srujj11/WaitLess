# Phase 4 â€” Staff Dashboard & Display Board

**Goal:** Staff can create and run queues; a TV in the waiting room shows "Now serving".
**You (the Owner) will learn:** authentication flow in the frontend, protected routes, role-based thinking, building a control panel UI, preventing double-clicks and stale data.
**Needs AWS?** No â€” uses `AUTH_MODE=dev` with the local server. Real login (Cognito) arrives in Phase 5.
**Explanation file to maintain:** `docs/learn/phase-04-staff-dashboard.md`

---

## Part 4.1 â€” Auth layer (works in dev mode now, Cognito later)

**Build:** `frontend/src/auth/`
- `AuthProvider` + `useAuth()` exposing `{ user, login, logout, getAuthHeaders, loading }`.
- Two **modes** chosen by `VITE_AUTH_MODE`: `dev` (a simple "Sign in as staff" form storing a fake user id; sends `X-Dev-User`) and `cognito` (a clearly marked placeholder to be implemented in Phase 5).
- `ProtectedRoute` that redirects to `/staff/login` when not signed in.
- `staffApi.js` using `getAuthHeaders()` for every staff call.
- Show a visible **"DEV MODE"** banner when the dev auth mode is active.

**Done when:** `/staff` is blocked until login; tests for `ProtectedRoute` and `AuthProvider`.
**Commit:** `feat(frontend): add auth provider with dev mode and protected routes`

## Part 4.2 â€” Queue management screens

**Build:**
- `/staff` dashboard: cards for "my queues" (name, status, waiting count), "Create queue" button, empty state for first-time users.
- Create/edit queue form: name, organisation name, prefix (1â€“3 letters), average service minutes, max waiting, timezone (default `Asia/Kolkata`), grace minutes.
- Open / Pause / Close buttons with a confirmation for Close.

**Done when:** a staff user can create a queue and see it listed; form validation tests.
**Commits:** `feat(frontend): add staff dashboard with my queues list` â†’ `feat(frontend): add create and edit queue form with status controls`

## Part 4.3 â€” Live control panel (the main screen)

**Build:** route `/staff/queues/:queueId`:
- Big **"Now serving"** card (token code, name, how long they've been in that state).
- Buttons that only enable when valid: **Call next**, **Start**, **Complete**, **Skip**, **Recall**.
- Waiting list below: order exactly as the backend orders it, priority badge, time waiting, visitor name.
- Prevent double-clicks (disable while the request runs) and show clear errors (e.g. 409 "someone else already called this token").
- After each action, refresh data from the server (the server is the truth â€” avoid fake "optimistic" updates here and explain why in the notes).
- Poll every 5 seconds for new joiners (reuse the polling hook style from Phase 3).
- Keyboard shortcuts: `N` = call next, `C` = complete (with an on-screen hint). Don't trigger while typing in inputs.

**Done when:** a full cycle works end-to-end with the local backend. Tests for button enable/disable logic.
**Commits:** `feat(frontend): add live queue control panel with token actions` â†’ `feat(frontend): add waiting list, priority badges and keyboard shortcuts`

## Part 4.4 â€” Summary strip

**Build:** a stats row on the control panel using `GET /queues/:id/summary`: served today, waiting now, skipped, cancelled, average service time.

**Done when:** numbers match what the Owner sees in the list. Test with mocked API data.
**Commit:** `feat(frontend): add daily summary strip to control panel`

## Part 4.5 â€” TV display board

**Build:** public route `/board/:queueId` (no login):
- Full-screen layout: queue name, **NOW SERVING** in huge letters, then "Next up" showing the next 3 **token codes only** (no names â€” privacy).
- Auto-refresh every 3â€“5 seconds, high contrast, readable from 5 meters, no scrollbars.
- Optional chime when the "now serving" code changes (**muted by default**; a button to enable because browsers block auto-sound). Add a "fullscreen" button.

**Done when:** opens full-screen and updates when staff call the next person.
**Commit:** `feat(frontend): add public tv display board`

## Part 4.6 â€” Tests and polish

**Build:**
- Component tests for the control panel states (no queue, nobody waiting, someone called, error).
- Responsive layout so it also works on a tablet at the counter.
- Update `docs/api.md` if any endpoint behaviour was clarified.

**Commit:** `test(frontend): cover staff panel states and improve tablet layout`

## Part 4.7 â€” Explanation + demo script

**Build:**
- Complete `docs/learn/phase-04-staff-dashboard.md`.
- Add `docs/demo-local.md`: a 5-step script to demo the whole local app (visitor phone + staff laptop + TV board).

**Commits:** `docs: add local demo walkthrough` â†’ `docs: add phase 4 explained notes`

---

## Phase 4 wrap-up
Tag `phase-4-complete`. This is the first moment the app is **fully usable locally**. In the Phase Report, include the demo steps and suggest the Owner records a short screen capture (optional).

## Seed interview questions
1. Authentication vs authorization â€” what is the difference? Show an example from our app.
2. What is a protected route and how did you build it?
3. What is a JWT, in simple words? (Preview of Phase 5.)
4. Why did we design `AuthProvider` with two modes?
5. Why do we re-fetch from the server after each action instead of updating the screen ourselves?
6. How do you prevent a staff member double-clicking "Call next"? What does the backend do if it happens anyway?
7. Why does the TV board show only token codes and not names?
8. Why is the TV chime muted by default?
9. How did you decide which buttons are enabled at which moment?
10. How would the dashboard change for a hospital with 20 counters?
11. How do you test a component that calls an API?
12. What does "single source of truth" mean here?
