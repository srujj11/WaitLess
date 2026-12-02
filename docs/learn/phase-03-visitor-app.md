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
