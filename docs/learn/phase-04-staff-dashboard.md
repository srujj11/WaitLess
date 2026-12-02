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
