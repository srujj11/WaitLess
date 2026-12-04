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


## Part 7.2 — Email notifications with SES (event-driven)
### What we built (in simple words)
Instead of slowing down **Join queue** or **Call next** to send emails inline, `TokensTable` emits DynamoDB Stream events whenever a token changes. A dedicated `NotifierFunction` Lambda catches those stream events and sends clean text + HTML emails via Amazon SES (`CALLED` and "Almost your turn").

### How it works, step by step
1. `infra/template.yaml` enables `StreamSpecification: NEW_AND_OLD_IMAGES` on `TokensTable`, wires `NotifierFunction` with `ses:SendEmail` permission scoped to `SenderEmail`, and sets `MaximumRetryAttempts: 2` + `NotifierDeadLetterQueue`.
2. `Token` tracks `notifiedNear` and `notifiedCalled`, updated atomically via `try_claim_notification` (`ConditionExpression="attribute_not_exists(#flag) OR #flag = :false"`) so Lambda retries never send duplicate emails.
3. Plain-text and minimal HTML templates exclude tracking pixels and link straight to `/t/{tokenId}`. Any SES failure is caught and logged so one unverified/bounced address never stalls other visitors in the batch.
4. **Option A / Sandbox note (ADR 004):** In AWS `ap-south-1`, SES starts in sandbox mode (sending only to verified emails until production access is granted); live SES sender verification awaits AWS account sign-in.

### Where to find it in the code
- `infra/template.yaml` — `TokensTable` stream, `NotifierFunction`, and `NotifierDeadLetterQueue`.
- `backend/src/waitless/handlers/notifier.py` & `backend/tests/test_notifier.py` — stream parser, templates, and idempotency tests.
- `backend/src/waitless/repositories/dynamodb.py` — atomic `try_claim_notification`.


## Part 7.3 — QR code poster
### What we built (in simple words)
Staff can open `/staff/queues/:queueId/poster` (linked directly from the Staff Dashboard and Control Panel) to generate a printable A4 poster with their queue's QR code, fallback short URL, **Print poster**, and **Download PNG** buttons.

### How a QR code works (simply)
A QR code is just a web address (`https://.../q/demo-clinic`) drawn as a black-and-white grid of squares. Any phone camera reads those squares back into text and opens the browser straight to the join page—no special app required.

### Where to find it in the code
- `frontend/src/pages/QueuePosterPage.jsx` & `QueuePosterPage.test.jsx`
- `frontend/src/styles/global.css` (`@media print` rules for A4 layout and `.no-print`)
- `frontend/src/App.jsx`, `StaffDashboardPage.jsx`, `StaffControlPanelPage.jsx`
