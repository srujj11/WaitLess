# Phase 4 — Staff Dashboard & Display Board (Explained Simply)

## The one-line summary
We give clinic staff a protected control panel to manage queues and call the next patient, plus a distraction-free waiting-room TV screen showing "Now serving".

## Part 4.1 — Auth layer (dev mode now, Cognito later)
### What we built (in simple words)
Visitors don't need passwords, but staff members must sign in before controlling a queue. We built an `AuthProvider` wrapper that currently runs in **DEV MODE** (letting you sign in locally as `dev-staff-1` and sending the `X-Dev-User` header), with a clear switch for real Amazon Cognito login in Phase 5—without rewriting any staff pages.

### How it works, step by step
1. `AuthContext.jsx` reads `VITE_AUTH_MODE` (`dev` vs `cognito`) and provides `{ user, authMode, login, logout, getAuthHeaders, loading }`.
2. `ProtectedRoute.jsx` checks `user`; if nobody is signed in, it redirects to `/staff/login`.
3. `Layout.jsx` displays a clear yellow **DEV MODE** banner whenever local dev auth is active so nobody confuses dev mode with production security.
4. `staffApi.js` wraps all 10 staff endpoints and passes `getAuthHeaders()` on every call.

### Words you should know
- **Protected route** — a React route wrapper that checks login state and sends unauthenticated users to `/staff/login`.
- **Auth provider (React Context)** — a shared wrapper at the top of `<App />` so any page can read who is signed in without passing props down ten levels.

### Where to find it in the code
- `frontend/src/auth/AuthContext.jsx` & `ProtectedRoute.jsx` — auth state and route guard.
- `frontend/src/pages/StaffLoginPage.jsx` — staff login screen.
- `frontend/src/api/staffApi.js` — authenticated staff API functions.
- `frontend/src/auth/AuthProvider.test.jsx` — tests for protected redirect and dev login headers.

## Part 4.2 — Queue management screens
### What we built (in simple words)
Before running a line, staff need a home screen listing their counters (`/staff`) and a form to create or configure a queue (`/staff/queues/new` and `/staff/queues/:queueId/edit`). We added queue cards showing each queue's live waiting count, an empty-state guide for first-time users, form validation for prefix/limits/timezone, and Open/Pause/Close controls with an extra confirmation before closing a queue.

### How it works, step by step
1. `StaffDashboardPage` calls `listMyQueues()` and fetches `getQueue(queueId)` in parallel via `Promise.allSettled` so every card displays its live waiting count.
2. `QueueFormPage` handles both creating a new queue (`POST /queues`) and editing an existing one (`PATCH /queues/:id`).
3. Clicking **Close** opens an inline "Close this queue?" confirmation so a single accidental tap doesn't shut down the clinic line.

### Words you should know
- **Empty state** — a friendly screen with a clear "Create your first queue" action when a new user has zero queues yet.
- **Defensive confirmation** — asking "Are you sure?" before destructive or hard-to-undo actions like closing a queue.

### Where to find it in the code
- `frontend/src/pages/StaffDashboardPage.jsx` & `StaffDashboardPage.test.jsx` — staff queue list and empty state.
- `frontend/src/pages/QueueFormPage.jsx` & `QueueFormPage.test.jsx` — create/edit form and Open/Pause/Close controls.

## Part 4.3 — Live control panel (the main screen)
### What we built (in simple words)
This is the receptionist or doctor's main counter screen (`/staff/queues/:queueId`). It shows who is currently being served, enables only the legal next buttons (`Call next`, `Start`, `Complete`, `Skip`, `Recall`), lists waiting visitors in exact backend order with priority stars, prevents double-clicks, and supports `N` (call next) and `C` (complete) keyboard shortcuts.

### How it works, step by step
1. `useStaffQueue(queueId)` polls queue info, tokens, and summary every 5 seconds (pausing when the tab is hidden).
2. `actionBusy` disables all buttons while an API call runs, and `runAction()` always calls `refresh()` afterward so the server remains the single source of truth instead of guessing state locally.
3. The waiting list renders tokens in `waitingOrder` (priority first, then number) with how many minutes each visitor has waited.
4. A `keydown` listener maps `N` to Call next and `C` to Complete—skipping whenever the user is typing inside an `<input>`, `<textarea>`, or `<select>`.

### Words you should know
- **Single source of truth** — re-fetching fresh state from the backend after every action so two staff screens never drift out of sync or show fake optimistic updates on a `409 Conflict`.
- **Double-click guard (`actionBusy`)** — disabling buttons during an in-flight request so rapid taps don't fire duplicate calls.

### Where to find it in the code
- `frontend/src/hooks/useStaffQueue.js` — 5-second staff polling hook.
- `frontend/src/pages/StaffControlPanelPage.jsx` — Now Serving card, buttons, waiting/skipped lists, and shortcuts.
- `frontend/src/utils/timeFormat.js` — `formatMinutesSince()` helper.
- `frontend/src/pages/StaffControlPanelPage.test.jsx` — tests for button guards, priority order, shortcuts, and `409` errors.

## Part 4.4 — Summary strip
### What we built (in simple words)
At a glance, staff want to know how the day is going: how many patients have been served, how many are waiting, how many skipped or cancelled, and the current service speed. We added a compact `SummaryStrip` row at the top of the control panel powered by `GET /queues/:id/summary`.

### How it works, step by step
1. `SummaryStrip.jsx` renders 5 stat boxes (`Served today`, `Waiting now`, `Skipped`, `Cancelled`, `Avg service`) from `summary`.
2. In `global.css`, `.summary-strip` displays 2 columns on narrow mobile screens and expands cleanly to 5 columns across tablet/desktop screens.

### Words you should know
- **KPI strip (Key Performance Indicator strip)** — a compact row of live numbers giving staff situational awareness without opening an analytics report.

### Where to find it in the code
- `frontend/src/components/SummaryStrip.jsx` — 5-metric summary row.
- `frontend/src/pages/StaffControlPanelPage.test.jsx` — summary metrics test.

## Part 4.5 — TV display board
### What we built (in simple words)
A clinic waiting room has a TV mounted on the wall so people can look up and see which token is currently being called. We built `/board/:queueId` as a public, dark, high-contrast full-screen board readable from 5 meters away, showing **NOW SERVING** and the next 3 token codes—with **no visitor names** for privacy, a Fullscreen button, and an optional Web Audio chime that starts muted by default.

### How it works, step by step
1. `App.jsx` renders `/board/:queueId` outside `<Layout>` so no navigation bars waste TV screen space (`100vh` with `overflow: hidden`).
2. `useBoardStatus(queueId)` polls `GET /queues/:id` every 4 seconds (pausing if hidden).
3. `DisplayBoardPage` plays a gentle Web Audio API chime only when `soundEnabled` is turned on by a click and `nowServing` changes to a new token code.

### Words you should know
- **Autoplay restriction** — modern browsers block websites from playing sound until the user clicks a button, which is why the board chime starts muted with an "Enable chime" toggle.
- **Privacy by design** — showing `A-003` instead of `"Asha Sharma"` on a public lobby TV protects patient/visitor privacy.

### Where to find it in the code
- `frontend/src/hooks/useBoardStatus.js` — 4-second board polling hook.
- `frontend/src/pages/DisplayBoardPage.jsx` — full-screen board, Web Audio chime, and fullscreen toggle.
- `frontend/src/pages/DisplayBoardPage.test.jsx` — tests verifying token-only display and muted-by-default sound button.

## Part 4.6 & 4.7 — Tests, tablet polish, and local demo
### What we built (in simple words)
Staff often run the dashboard on a counter tablet instead of a phone or full laptop. We updated the action buttons (`Call next`, `Start`, `Complete`, `Skip`) into a responsive `.action-grid` (2×2 on phones, 4-across on tablets), added tests covering every control-panel state (`CALLED`, `SERVING`, `SKIPPED`, empty, error), and wrote a 5-step `docs/demo-local.md` script to show off the visitor phone + staff laptop + TV board working together locally.

### How it works, step by step
1. `global.css` renders `.action-grid` as 2 columns on `<768px` and 4 columns at `>=768px`, matching `.summary-strip`'s 2-column / 5-column tablet layout.
2. `StaffControlPanelPage.jsx` uses a `shortcutRef` so `window` keyboard listeners never drop events during re-renders.
3. `docs/demo-local.md` walks through running `npm run dev:backend` + `npm run dev:frontend` across three browser views.

### Words you should know
- **End-to-end local usability** — Phase 4 is the first milestone where the entire Visitor + Staff + TV Board loop runs completely locally with zero AWS setup.

### Where to find it in the code
- `frontend/src/styles/global.css` — `.action-grid` and tablet responsive rules.
- `frontend/src/pages/StaffControlPanelPage.test.jsx` — tests for all token states and error handling.
- `docs/demo-local.md` — 5-step local demo script.

---

## Interview questions & simple answers

### Q1. Authentication vs authorization — what is the difference? Show an example from our app. *(Concept)*
**Answer:** **Authentication** checks *who you are* (401 if not signed in)—for example signing in as `dev-staff-1` in `AuthContext` (or Cognito JWT in Phase 5). **Authorization** checks *whether you have permission* (403 if not)—for example `QueueService._require_owner()` verifying that `dev-staff-1` owns `demo-clinic` before allowing `call_next` or `PATCH /queues/{id}`.

### Q2. What is a protected route and how did you build it? *(About our project)*
**Answer:** A protected route (`ProtectedRoute.jsx`) wraps staff pages like `/staff` and `/staff/queues/:queueId`. It reads `user` from `useAuth()`, shows a spinner while loading, and redirects unauthenticated visitors to `<Navigate to="/staff/login" replace />` while remembering where they wanted to go.

### Q3. What is a JWT, in simple words? *(Concept)*
**Answer:** A JSON Web Token (JWT) is a digitally signed digital ID badge issued by an auth server like Amazon Cognito when staff log in. Every API request sends it in the `Authorization: Bearer ...` header, and API Gateway verifies the signature before passing the user's `sub` ID to our Lambda handler.

### Q4. Why did we design `AuthProvider` with two modes? *(About our project)*
**Answer:** Supporting both `dev` (`X-Dev-User` header) and `cognito` behind one `useAuth()` interface (`getAuthHeaders()`, `login()`, `logout()`) let us build and test the entire Staff Dashboard locally in Phase 4 before setting up an AWS account in Phase 5, without changing any dashboard components later.

### Q5. Why do we re-fetch from the server after each action instead of updating the screen ourselves? *(About our project)*
**Answer:** In `StaffControlPanelPage.jsx`, `runAction()` always calls `refresh()` in `finally` rather than guessing the next state locally. If two staff members act at once or a background update changed the queue, re-fetching guarantees the screen shows the server's true state (single source of truth).

### Q6. How do you prevent a staff member double-clicking "Call next"? What does the backend do if it happens anyway? *(What if / scenario)*
**Answer:** On the frontend, `actionBusy` disables all action buttons while `callNextToken()` is in flight. Even if two different staff laptops click "Call next" at the exact same millisecond, the backend's conditional write (`expected_status=WAITING`) fails the second request with `409 Conflict` instead of calling the same token twice.

### Q7. Why does the TV board show only token codes and not names? *(About our project)*
**Answer:** `/board/:queueId` is a public screen in a crowded clinic or bank waiting room. Showing only `A-003` and `nextUp` codes (and never calling any staff endpoint with visitor names) protects visitor privacy while keeping everyone informed.

### Q8. Why is the TV chime muted by default? *(About our project)*
**Answer:** Modern browsers block websites from playing audio automatically before a user interacts with the page. Starting `DisplayBoardPage` muted with an explicit **"Enable chime"** button gives browsers the required click gesture and avoids silent audio errors or annoying TVs that should stay quiet.

### Q9. How did you decide which buttons are enabled at which moment? *(About our project)*
**Answer:** The button rules match Phase 1's state machine: `Call next` and `Recall` require `!activeToken` (plus `waitingCount > 0` for `Call next`); `Start` and `Skip` require `activeToken.status === "CALLED"`; `Complete` requires `activeToken.status === "SERVING"`.

### Q10. How would the dashboard change for a hospital with 20 counters? *(What if / scenario)*
**Answer:** Each counter/doctor can be its own `Queue` (`OPD-1`, `OPD-2`, ...), or we could add a multi-counter **composite display board** (`/board/org/:orgId`) showing `Counter 1 → A-012 | Counter 2 → B-004` side by side, plus role-based access so supervisors can view all 20 queues at once.

### Q11. How do you test a component that calls an API? *(Concept)*
**Answer:** In Vitest (`StaffControlPanelPage.test.jsx`, `QueueFormPage.test.jsx`), we spy on and mock functions in `staffApi` and `visitorApi` (`vi.spyOn(staffApi, "callNextToken").mockResolvedValueOnce(...)`) and assert both what appears on screen and that the exact auth headers and payloads were sent.

### Q12. What does "single source of truth" mean here? *(Concept)*
**Answer:** It means the backend database (via `QueueService`)—not temporary React state in a browser tab—decides who is `CALLED`, `SERVING`, or `COMPLETED`. Whenever any action finishes or fails, `StaffControlPanelPage` refreshes from the server so the UI matches reality.

---

## 30-second pitch for this phase
> "In Phase 4, I completed WaitLess's local application by building the protected Staff Dashboard (`/staff`), queue create/edit screens with Close confirmation, a live tablet-friendly Control Panel (`/staff/queues/:queueId`) with state-guarded actions, `N`/`C` keyboard shortcuts, a 5-metric daily summary strip, and a full-screen public TV Display Board (`/board/:queueId`) that shows token codes only (no names) with an opt-in Web Audio chime."
