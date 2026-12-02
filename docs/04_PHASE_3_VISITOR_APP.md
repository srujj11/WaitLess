# Phase 3 â€” Visitor App

**Goal:** The mobile-first web app a visitor uses: open link â†’ join queue â†’ watch their token live.
**You (the Owner) will learn:** React components and hooks, API calls, polling, loading/error states, responsive and accessible design.
**Needs AWS?** No â€” talks to the local dev server from Phase 2 (`npm run dev:backend`).
**Explanation file to maintain:** `docs/learn/phase-03-visitor-app.md`

> Design goal: a nervous patient in a clinic reads it in 2 seconds. **Big number, big status, almost no clutter.** Design for a 360px-wide phone first.

---

## Part 3.1 â€” API client and config

**Build:** `frontend/src/api/`
- `client.js`: small `request()` wrapper around `fetch` (base URL from `VITE_API_URL`, JSON in/out, timeout, turns the backend's error JSON into a friendly `ApiError` with `code` and `message`).
- `visitorApi.js`: `getQueue`, `joinQueue` (adds an `Idempotency-Key` header, generated once per form submit), `getToken`, `cancelToken`.
- Unit tests with a mocked `fetch` (success, 404, 409, network failure).

**Done when:** tests pass. Explain in notes why the API URL comes from an env variable and why a *frontend* env variable must never hold secrets.
**Commit:** `feat(frontend): add api client and visitor api functions`

## Part 3.2 â€” Design basics and shared components

**Build:**
- `styles/` CSS variables (colors with good contrast, spacing scale, font sizes, radius), mobile-first layout, light + dark friendly.
- Components in `components/`: `Button`, `Card`, `StatusBadge` (colors for each token status, **never rely on color alone** â€” add text/icon), `Spinner`, `ErrorMessage`, `Toast` (or simple inline alerts), `PageLayout`.
- Small component tests for `StatusBadge` and `Button`.

**Done when:** a temporary `/styleguide` route shows all components (remove or keep it behind a dev flag).
**Commit:** `feat(frontend): add design tokens and shared ui components`

## Part 3.3 â€” Queue landing and join page

**Build:**
- Route `/q/:queueId`: loads public queue info (name, org, status, people waiting, estimated wait). Handles loading, not found, paused, closed, full.
- Join form: name (required), email (optional, with a plain-words hint "only used to tell you when it's your turn"), checkbox "I need priority assistance (staff may check)". Validate on the client too.
- On success â†’ redirect to `/t/:tokenId`.
- `/` home page: simple "Enter queue code" box (for demo) + short explanation of the product.

**Done when:** with the dev server seeded, a visitor can join from the browser. Component tests for validation and error states.
**Commit:** `feat(frontend): add queue landing page and join form`

## Part 3.4 â€” Live token page

**Build:**
- Route `/t/:tokenId`: giant token code, status badge, **people ahead**, **estimated wait**, queue name, time joined.
- Hook `hooks/useTokenStatus.js`: polls `getToken` every 5 seconds (pause when the browser tab is hidden, resume when visible; stop when the token is finished). **Design its return shape (`{ data, error, loading, connectionMode }`) so Phase 6 can swap polling for WebSocket without changing the page.**
- State-specific messages: WAITING, "You're next" (position 1), CALLED ("Please go to the counter now" with strong visual), SERVING, COMPLETED ("Thank you"), SKIPPED ("You were skipped â€” ask at the desk or rejoin"), CANCELLED.
- Remember the visitor's active token in `localStorage` so reopening the site takes them back; clear it when finished. Explain the privacy trade-off in the notes.

**Done when:** the Owner can open two browser windows (visitor + curl as staff) and watch the page change. Hook tests with fake timers.
**Commits:** `feat(frontend): add live token status page with polling hook` â†’ `feat(frontend): remember active token and show state-specific messages`

## Part 3.5 â€” Cancel and edge cases

**Build:**
- "Leave the queue" button with a confirmation step â†’ calls cancel.
- Edge cases: invalid token link, offline (show "Reconnectingâ€¦" banner but keep the last known data), server error with retry button, queue paused while waiting (info banner).
- "Add to home screen" friendly meta tags + a simple web app manifest and icon (basic PWA feel, no service worker needed yet).

**Done when:** each edge case is covered by a test or a documented manual check.
**Commit:** `feat(frontend): add leave-queue flow and offline and error handling`

## Part 3.6 â€” Accessibility and responsive polish

**Build:**
- Keyboard navigation, visible focus, labels on inputs, `aria-live="polite"` region so screen readers announce status changes, sufficient contrast, tap targets â‰¥ 44px.
- Test on widths 360, 768, 1280 (describe results in the notes).
- Run Lighthouse (or `npx lighthouse`) once; record scores for accessibility and performance in `docs/learn` (real numbers only).

**Done when:** no obvious a11y problems; notes list what was checked.
**Commit:** `feat(frontend): improve accessibility and responsive layout`

## Part 3.7 â€” Explanation

**Build:** complete `docs/learn/phase-03-visitor-app.md`. Add a screenshot or two to `docs/images/` if possible (ask the Owner to take them if you can't).
**Commit:** `docs: add phase 3 explained notes`

---

## Phase 3 wrap-up
Tag `phase-3-complete`. Phase Report: step-by-step "how to run backend + frontend and join a queue".

## Seed interview questions
1. What is React? What are components, props, state and hooks?
2. What is a custom hook? Explain `useTokenStatus`.
3. How does polling work, and what are its drawbacks? What would you use instead? (You'll build that in Phase 6.)
4. Why do we pause polling when the tab is hidden?
5. How do you handle loading, empty and error states, and why does it matter?
6. What does "mobile-first" mean and how did you apply it?
7. Why did we store the token id in `localStorage`? What are the risks?
8. What is an idempotency key on the frontend, and when is it generated?
9. How did you make the page accessible? Name three things.
10. Why can't we hide secrets in frontend environment variables?
11. What is a PWA manifest?
12. How would you test a component that depends on timers?
