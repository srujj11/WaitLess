# Phase 7 — Notifications, QR Poster & Automation (Explained Simply)

> **Option A Status (ADR 004):** Browser turn alerts, printable QR posters, DynamoDB Streams notifier + SES templates/IAM, and EventBridge no-show sweeper are implemented and unit-tested locally with `FakeClock`, `moto`, and fake AWS clients. Live SES sender verification and CloudWatch/EventBridge runs in `ap-south-1` await an active AWS account.

## The one-line summary
WaitLess now taps you on the shoulder when your turn is close, prints a scannable QR poster for clinic walls, emails updates safely via DynamoDB Streams + SES, and automatically marks no-shows skipped after the grace timer expires.

## Part 7.1 — Browser alerts (sound, vibration, notification)
### What we built (in simple words)
Visitors can tap **Alert me** on their ticket screen to opt in to a sound chime, phone vibration, and browser notification when they reach the threshold (default: 3 people ahead) or when they are `CALLED`.

### How it works, step by step
1. `useTurnAlerts` saves preferences (`enabled`, `threshold`) in `localStorage` and tracks whether it already alerted for `near` or `called` so polling refreshes never spam repeated chimes.
2. Permission (`Notification.requestPermission()`) is requested **only when the user taps Alert me** — never unexpectedly on page load.
3. If notifications are denied or unsupported, `useTurnAlerts` automatically shows an in-page alert banner and briefly flashes `document.title`.
4. **Honest limit:** Without a background Web Push server, browser alerts work while the ticket tab stays open or in the background, not after the browser is completely closed.

### Where to find it in the code
- `frontend/src/hooks/useTurnAlerts.js` & `useTurnAlerts.test.js`
- `frontend/src/pages/TokenPage.jsx`
- `docs/decisions/006-notification-channels.md` (why browser + email instead of SMS/DLT)
