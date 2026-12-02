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
