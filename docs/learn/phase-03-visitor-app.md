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

## Part 3.6 & 3.7 — Accessibility, responsive polish, and wrap-up
### What we built (in simple words)
Good apps work for everyone—whether someone is using a small 360px Android phone in bright sunlight, navigating only with a keyboard, or listening with a screen reader. We added a "Skip to content" link, strong `:focus-visible` outlines, 44px minimum button heights, a screen-reader `aria-live="polite"` announcement when token status changes, dynamic browser tab titles (`IT'S YOUR TURN (A-004) — WaitLess`), and responsive breakpoints for 360px, 768px, and 1280px screens.

### How it works, step by step
1. `Layout.jsx` renders a `.skip-link` that appears on Tab press so keyboard users can jump straight to `#main-content`.
2. `TokenPage.jsx` updates `document.title` and renders a visually hidden `.sr-only` region with `aria-live="polite"` so screen readers announce turns automatically.
3. `global.css` sets `overflow-x: hidden`, 44px tap targets on `.ui-btn` and `.ui-input`, and centered container widths at `768px` (`40rem`) and `1280px` (`44rem`).
4. **Honest audit note:** Automated Vitest + Testing Library tests verify labels, `role="alert"`, `role="status"`, and `aria-live="polite"` in DOM; manual visual viewport checks (`360px`, `768px`, `1280px`) and Lighthouse scores should be measured locally in Chrome DevTools (not yet run, so no scores are claimed here).

### Words you should know
- **`aria-live="polite"`** — an HTML attribute telling screen readers to speak updates automatically without interrupting what the user is currently reading.
- **Tap target (`44px`)** — making buttons and checkboxes at least `44×44px` so fingers don't tap the wrong thing on a phone.

### Where to find it in the code
- `frontend/src/components/Layout.jsx` — skip link and `#main-content` landmark.
- `frontend/src/styles/global.css` — `:focus-visible`, `.sr-only`, `.skip-link`, and responsive breakpoints.
- `frontend/src/pages/TokenPage.jsx` & `TokenPage.test.jsx` — `aria-live="polite"` region and dynamic `document.title`.

---

## Interview questions & simple answers

### Q1. What is React? What are components, props, state and hooks? *(Concept)*
**Answer:** React is a JavaScript library for building user interfaces out of reusable pieces called components (like our `Button` and `StatusBadge`). **Props** are read-only inputs passed into a component (like `status="CALLED"`), **state** (`useState`) is data that changes over time inside a component (like `visitorName`), and **hooks** (`useState`, `useEffect`, `useTokenStatus`) let function components manage state and side effects like fetching data.

### Q2. What is a custom hook? Explain `useTokenStatus`. *(About our project)*
**Answer:** A custom hook is a reusable JavaScript function starting with `use` that bundles React hooks together. Our `useTokenStatus(tokenId)` in `src/hooks/useTokenStatus.js` fetches the token, polls every 5 seconds, pauses when the browser tab is hidden, stops when `COMPLETED`/`CANCELLED`, and returns `{ data, error, loading, connectionMode, refresh }`.

### Q3. How does polling work, and what are its drawbacks? What would you use instead? *(About our project)*
**Answer:** Polling asks the backend `GET /tokens/{tokenId}` on a timer every 5 seconds. Its drawbacks are wasted requests when nothing changed and up to 5 seconds of delay before the visitor sees "Called". In Phase 6, we will replace polling with an API Gateway **WebSocket** push while keeping `useTokenStatus`'s return shape and polling as the fallback.

### Q4. Why do we pause polling when the tab is hidden? *(About our project)*
**Answer:** If a visitor switches to WhatsApp or locks their phone, `document.visibilityState` becomes `"hidden"`. Pausing the `setInterval` timer saves phone battery and avoids useless Lambda/API Gateway calls, and `visibilitychange` immediately refreshes when they switch back.

### Q5. How do you handle loading, empty and error states, and why does it matter? *(About our project)*
**Answer:** Every screen handles each state explicitly: `<Spinner />` while loading, friendly messages when a queue is `PAUSED`/`CLOSED` or `404` not found, and `<ErrorMessage onRetry={...} />` on failures. On `TokenPage`, if polling fails after initial load, we keep the last-known token visible under a `"Reconnecting…"` banner so a temporary clinic Wi-Fi drop doesn't hide the visitor's ticket number.

### Q6. What does "mobile-first" mean and how did you apply it? *(Concept)*
**Answer:** Mobile-first means writing CSS for small phones (360px wide) as the baseline and only adding `@media (min-width: 768px)` / `1280px` rules for larger screens. We used large `clamp(...)` typography for the token number, single-column stacking, `44px` minimum tap targets, and zero horizontal scrolling.

### Q7. Why did we store the token id in `localStorage`? What are the risks? *(About our project)*
**Answer:** Saving `waitless_active_token` in `localStorage` (`activeTokenStorage.js`) means a visitor who closes their browser and reopens WaitLess `/` is taken straight back to their live ticket, and we clear it automatically when `COMPLETED` or `CANCELLED`. The risk is that on a shared device/kiosk, the next person opening the browser could see the previous visitor's ticket—which is why we never store emails or sensitive info in `localStorage`.

### Q8. What is an idempotency key on the frontend, and when is it generated? *(About our project)*
**Answer:** `QueueJoinPage` generates one UUID key (`generateIdempotencyKey()`) in `idemKeyRef` per queue visit/submission attempt and sends it as `Idempotency-Key` in `joinQueue()`. If the visitor taps "Get my token" twice or retries after a timeout, the backend sees the same key and returns the existing token instead of issuing a second one.

### Q9. How did you make the page accessible? Name three things. *(About our project)*
**Answer:** (1) `StatusBadge` pairs colors with icons and text labels so color is never the only cue; (2) `TokenPage` uses an `aria-live="polite"` region so screen readers announce turn updates; (3) `Layout` provides a keyboard "Skip to content" link, explicit `<label htmlFor=...>` bindings, `:focus-visible` outlines, and `>= 44px` tap targets.

### Q10. Why can't we hide secrets in frontend environment variables? *(What if / scenario)*
**Answer:** Vite bundles `VITE_*` variables directly into static JavaScript files downloaded by every visitor's browser. Anyone opening DevTools → Sources or Network can read them, so only public values like `VITE_API_URL` belong there.

### Q11. What is a PWA manifest? *(Concept)*
**Answer:** `frontend/public/manifest.webmanifest` is a JSON file giving the browser WaitLess's name, icon (`icon.svg`), `start_url`, and theme color (`#0f766e`) so mobile users can tap "Add to Home Screen" without installing anything from an app store.

### Q12. How would you test a component that depends on timers? *(What if / scenario)*
**Answer:** In `useTokenStatus.test.js` and `TokenPage.test.jsx`, we call `vi.useFakeTimers()` and `await act(async () => { await vi.advanceTimersByTimeAsync(5000); })`, letting tests jump forward 5 or 15 seconds instantaneously without actually waiting in real time.

---

## 30-second pitch for this phase
> "In Phase 3, I built WaitLess's mobile-first React visitor app so anyone can scan a QR link (`/q/:queueId`), join without logging in using an idempotent submit, and track their live ticket (`/t/:tokenId`). It polls every 5 seconds via a reusable `useTokenStatus` hook (designed so Phase 6 WebSockets drop right in), pauses when the tab is hidden, preserves the last-known ticket offline, persists active tokens in `localStorage`, and includes keyboard/screen-reader accessibility and a PWA manifest."
