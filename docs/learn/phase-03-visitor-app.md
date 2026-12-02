# Phase 3 — Visitor App (Explained Simply)

## The one-line summary
We build the phone-friendly web app visitors use to join a queue in seconds and watch their live ticket number without logging in.

## Part 3.1 — API client and config
### What we built (in simple words)
Every screen in the Visitor app talks to our backend server. Instead of repeating `fetch(...)` and error-checking in every component, we built one messenger (`client.js`) that adds a 10-second timeout, parses JSON errors into a friendly `ApiError`, and reads the server address from `VITE_API_URL`. On top of it, `visitorApi.js` exposes four simple functions (`getQueue`, `joinQueue`, `getToken`, `cancelToken`).

### How it works, step by step
1. `getApiBaseUrl()` reads `import.meta.env.VITE_API_URL` (falling back to `http://localhost:8000` locally).
2. `request()` uses `AbortController` to cancel requests that hang past 10 seconds and converts backend `{"error": {"code", "message"}}` JSON into `ApiError`.
3. `joinQueue()` attaches an `Idempotency-Key` header (via `crypto.randomUUID()`) so double-tapping "Join" never creates two tickets.
4. Note on security: `VITE_*` variables are baked directly into browser JavaScript—anyone can view them in DevTools—so frontend env vars must **never** hold secrets or API keys.

### Words you should know
- **`VITE_*` environment variable** — a build-time setting Vite injects into browser JavaScript; safe for public URLs, never safe for passwords or secret keys.
- **`AbortController`** — a browser helper that cancels an in-flight `fetch()` request if it takes too long.

### Where to find it in the code
- `frontend/src/api/client.js` — `request()`, `ApiError`, `getApiBaseUrl()`.
- `frontend/src/api/visitorApi.js` — `getQueue`, `joinQueue`, `getToken`, `cancelToken`, `generateIdempotencyKey`.
- `frontend/src/api/visitorApi.test.js` — mocked `fetch` tests (200, 201, 404, 409, network failure).

## Part 3.2 — Design basics and shared components
### What we built (in simple words)
A nervous patient holding a phone wants big readable text, high-contrast buttons at least 44px tall for thumbs, and zero clutter. We set up mobile-first CSS variables (light and dark mode friendly) and built reusable building blocks (`Button`, `Card`, `StatusBadge`, `Spinner`, `ErrorMessage`, `Toast`, `Layout`) plus a dev-only `/styleguide` preview route.

### How it works, step by step
1. `tokens.css` defines colors, spacing, font sizes (including responsive `--text-token`), and `@media (prefers-color-scheme: dark)` overrides.
2. `StatusBadge` always pairs color with an icon and clear text label (`Waiting`, `Called — Go Now`, `Paused`) so color-blind users and screen readers never miss status changes.
3. `/styleguide` is wrapped in `import.meta.env.DEV`, so it helps us inspect components locally while automatically disappearing from production builds.

### Words you should know
- **Mobile-first CSS** — designing for small 360px phone screens first, then adding `@media (min-width: ...)` rules for tablets/desktops.
- **Design tokens** — named CSS variables (`--color-primary`, `--space-4`) so colors and spacing stay consistent everywhere.

### Where to find it in the code
- `frontend/src/styles/tokens.css` & `global.css` — variables and responsive layout rules.
- `frontend/src/components/` — `Button`, `Card`, `StatusBadge`, `Spinner`, `ErrorMessage`, `Toast`, `Layout`.
- `frontend/src/components/SharedComponents.test.jsx` — tests for `StatusBadge` and `Button`.

## Part 3.3 — Queue landing and join page
### What we built (in simple words)
When a visitor scans a clinic's QR code, their phone opens `/q/<queueId>`. They immediately see the clinic name, whether the line is open, how many people are waiting, and the estimated wait—followed by a three-field join form (name, optional email, and priority checkbox). For people typing a code manually, `/` provides a quick "Enter queue code" form.

### How it works, step by step
1. `QueueJoinPage.jsx` loads public queue info via `getQueue(queueId)` and handles loading, 404 not-found, `PAUSED`, and `CLOSED` states cleanly.
2. When the queue is `OPEN`, the join form validates the visitor's name (1–60 chars) and optional email before sending `joinQueue()`.
3. An `Idempotency-Key` is generated once per queue visit in `idemKeyRef` so retrying a slow submission never creates duplicate tickets.
4. On success, React Router navigates straight to `/t/<tokenId>`.

### Words you should know
- **Controlled form inputs** — React state (`useState`) holds what the user typed so we can validate and disable double-submissions easily.
- **`useRef` for idempotency** — keeps the same `Idempotency-Key` across accidental double clicks without triggering extra re-renders.

### Where to find it in the code
- `frontend/src/pages/Home.jsx` — queue code entry form.
- `frontend/src/pages/QueueJoinPage.jsx` — queue status summary and join form.
- `frontend/src/pages/QueueJoinPage.test.jsx` — tests for validation, paused state, 404, and navigation.

## Part 3.4 — Live token page
### What we built (in simple words)
Once a visitor gets their ticket (`/t/<tokenId>`), they should see their number in giant letters, how many people are ahead of them, and a clear banner telling them what to do ("You're next", "Please go to the counter now", or "Thank you"). A custom hook (`useTokenStatus`) automatically checks for updates every 5 seconds—but pauses when the visitor switches to another app or browser tab to save battery and server requests, and stops completely once the visit finishes.

### How it works, step by step
1. `useTokenStatus(tokenId)` fetches immediately, starts a 5-second `setInterval`, pauses on `document.visibilityState === "hidden"`, and stops when status becomes `COMPLETED` or `CANCELLED`.
2. It returns `{ data, error, loading, connectionMode, refresh }` so Phase 6 can swap `"polling"` for a live WebSocket without changing `TokenPage`.
3. `activeTokenStorage.js` saves the active `tokenId` in `localStorage` so reopening `/` jumps straight back to their live ticket, and clears it once finished.
4. **Privacy trade-off:** `localStorage` stays on the phone until cleared, so on a shared kiosk browser another person reopening `/` could see the previous ticket unless it finished or was cancelled. That's fine for personal phones, and why we avoid storing sensitive info like emails in `localStorage`.

### Words you should know
- **Polling** — asking the server "anything new?" on a regular timer (every 5 seconds) until WebSockets arrive in Phase 6.
- **`localStorage`** — small key-value storage inside the user's browser that survives page refreshes and closing tabs.

### Where to find it in the code
- `frontend/src/hooks/useTokenStatus.js` & `useTokenStatus.test.js` — 5s polling hook and fake-timer tests.
- `frontend/src/utils/activeTokenStorage.js` — `localStorage` helpers.
- `frontend/src/pages/TokenPage.jsx` & `TokenPage.test.jsx` — live ticket view and state-specific banners.

## Part 3.5 — Cancel and edge cases
### What we built (in simple words)
Real life is messy: people change their mind and leave the line, clinic wifi drops for 10 seconds, or staff pause the queue for lunch. We added a two-step "Leave the queue" confirmation so nobody cancels by accident, kept the visitor's last known ticket visible under a "Reconnecting…" banner when offline, showed a helpful notice if the queue pauses while waiting, and added a PWA manifest + icon so visitors can pin WaitLess to their phone home screen.

### How it works, step by step
1. Tapping "Leave the queue" reveals an inline confirmation ("Keep my spot" vs. "Yes, leave queue") before calling `cancelToken(tokenId)`.
2. When `error` happens during polling *after* we already loaded `data`, `TokenPage` keeps showing the ticket instead of replacing the whole screen with an error box, and displays a "Reconnecting…" banner with "Retry now".
3. `window` `offline`/`online` listeners immediately detect dropped connections and trigger a refresh once connectivity returns.
4. `manifest.webmanifest` + `icon.svg` + meta tags in `index.html` give browsers an app name, icon, and theme color for "Add to Home Screen".

### Words you should know
- **PWA manifest (`manifest.webmanifest`)** — a small JSON file describing your web app's name, icon, and theme color so phones can install it like an app shortcut.
- **Graceful degradation** — keeping useful last-known information visible when the network hiccups instead of showing a blank error page.

### Where to find it in the code
- `frontend/src/pages/TokenPage.jsx` — cancel confirmation, offline/paused banners, and 404 screen.
- `frontend/public/manifest.webmanifest` & `icon.svg` — PWA metadata and icon.
- `frontend/index.html` — manifest link and mobile meta tags.
- `frontend/src/pages/TokenPage.test.jsx` — tests for cancel, offline fallback, paused queue, and 404.
