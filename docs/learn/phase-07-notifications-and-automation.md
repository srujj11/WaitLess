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


## Part 7.4 — Auto no-show sweeper
### What we built (in simple words)
An EventBridge Scheduler rule (`rate(1 minute)`) triggers `handlers/sweeper.py` every minute to check open queues and automatically mark `CALLED` tokens as `SKIPPED` when a visitor has not arrived past `grace_minutes` — immediately updating every screen via WebSocket broadcast.

### How it works, step by step
1. `QueuesTable` exposes GSI `status-index` (`status` -> `queueId`), so the sweeper queries only `OPEN` queues (`PAUSED`/`CLOSED` queues are untouched, and we never run an expensive full-table Scan).
2. Using `QueueService.sweep_expired_called_tokens()`, any `CALLED` token where `now - called_at > grace_minutes` transitions via `_transition(..., expected_status=CALLED)` and broadcasts `"token_auto_skipped"`.
3. Because `_transition` enforces `expected_status=CALLED` via a DynamoDB conditional write (`ConflictError` caught safely), two sweeper runs colliding—or staff clicking **Start serving** at the exact same millisecond—will never conflict or double-modify a token.
4. **AWS Free Tier note:** EventBridge Scheduler includes 14,000,000 free invocations/month (1/min is ~43,800/month — ~0.3% of free tier) and AWS Lambda gives 1,000,000 free requests/month forever.

### Where to find it in the code
- `infra/template.yaml` — `QueuesTable` (`status-index`) and `SweeperFunction` (`ScheduleV2: rate(1 minute)`).
- `backend/src/waitless/domain/service.py` — `sweep_expired_called_tokens()`.
- `backend/src/waitless/handlers/sweeper.py` & `backend/tests/test_sweeper.py`


## Part 7.5 — Cleanup and data lifecycle
### What we built & decided (in simple words)
We verified DynamoDB TTL settings across our tables (`30 days` on `TokensTable`, `2 hours` on `ConnectionsTable`, plus expiry on `CountersTable`) and documented WaitLess's complete personal data inventory and retention rules in [docs/privacy.md](../privacy.md).

We intentionally left queue open/close controls manual for staff rather than adding timed auto-closing in the sweeper, because clinics and service desks frequently finish serving visitors slightly past nominal closing times—auto-closing mid-queue would disrupt active care.

## Interview Questions & Answers (Phase 7)

1. **What is event-driven architecture? Where do we use it?**  
   Instead of having Service A call every downstream task synchronously inside one user click, Service A saves a state change and emits an event; independent workers react asynchronously. WaitLess uses event-driven design in `TokensTable` DynamoDB Streams triggering `NotifierFunction` for emails, and EventBridge Scheduler triggering `SweeperFunction` every minute.

2. **What are DynamoDB Streams and why use them here instead of sending the email inside the "call next" request?**  
   DynamoDB Streams emit an ordered log whenever items are created, updated, or deleted. Decoupling emails onto the stream keeps **Call next** fast (~milliseconds) even if SES is slow or returns a sandbox error, and lets us handle both `CALLED` and downstream position shifts (`Almost your turn`) in one place cleanly.

3. **What is the SES sandbox? How would you go to production?**  
   New AWS accounts start in the SES Sandbox (`ap-south-1`): you can only email addresses/domains you explicitly verified yourself, with low daily sending limits. To move to production, you verify a custom domain (`DKIM` + `SPF` DNS records), submit an AWS SES Production Access request explaining opt-in queue notifications and bounce handling, and configure suppression lists.

4. **Why didn't we use SMS? What would be needed in India?**  
   Sending transactional SMS in India legally requires **TRAI DLT registration** (business entity KYC, sender header registration, and pre-approved template IDs) plus per-SMS carrier fees. Using browser alerts + optional email (documented in `docs/decisions/006-notification-channels.md`) keeps WaitLess free and zero-registration.

5. **What does "idempotent" mean? How do we avoid sending two emails for the same event?**  
   An operation is **idempotent** if running it twice produces the same final effect as running it once. In `NotifierFunction`, `try_claim_notification` runs a DynamoDB conditional `update_item` (`attribute_not_exists(#flag) OR #flag = :false`) to claim `notifiedCalled` / `notifiedNear` before calling SES, so Lambda stream retries never send duplicate emails.

6. **What is EventBridge Scheduler? How is it different from a cron job on a server?**  
   EventBridge Scheduler is a managed AWS timer (`rate(1 minute)`) that invokes Lambda directly—no EC2 server running `crond` 24/7, no server patching, zero idle cost when between ticks, and automatic retries.

7. **Why does the sweeper loop over open queues instead of scanning all tokens?**  
   A DynamoDB `Scan` reads every row across the entire historical tokens table, burning RCUs and slowing down as data grows. Instead, `SweeperFunction` queries `QueuesTable`'s `status-index` GSI for `status = "OPEN"` only, then queries today's partition `queueId#YYYY-MM-DD` for each open queue.

8. **What happens if the sweeper runs twice at once?**  
   WaitLess uses optimistic conditional writes (`expected_status=CALLED`). If two sweeper invocations race—or if staff click **Start serving** at the same instant—the second writer gets `ConditionalCheckFailedException` (`ConflictError`), which the sweeper catches and safely skips.

9. **Why must the browser notification permission be asked only after a user action?**  
   Modern browsers block or penalize permission prompts fired automatically on page load, and users reject prompts before knowing why a page wants permission. Asking only when the visitor taps **Alert me** builds trust and works reliably in Safari/Chrome/Firefox.

10. **What are the limits of browser notifications without Web Push?**  
    In-page `Notification` API calls, audio chimes, and vibration run inside JavaScript on the open page, so they work when the tab is open or minimized in the background—but stop if the visitor closes the browser completely (full background waking would require Service Worker Web Push + VAPID keys).

11. **What is TTL in DynamoDB? Is deletion exact?**  
    Time To Live (`ttl`) is a Unix-epoch attribute telling DynamoDB when an item expires. Deletion runs as an asynchronous background job and can lag up to ~48 hours—it is great for automated storage hygiene and privacy cleanup, not exact-second access expiration.

12. **How does a QR code work?**  
    A QR code encodes short text—here `https://<app>/q/<queueId>`—into a square 2D error-corrected grid of dark and light modules. Phone cameras decode the grid straight back into that URL so visitors open the join form without installing an app.

13. **What personal data do you store and how do you protect it?**  
    Only `visitorName` and optional `visitorEmail` on tokens (plus staff Cognito login and anonymous `connectionId`s). Public board/status APIs and WebSocket pushes contain zero names or emails, visitor tickets use unguessable `tok_...` IDs, staff routes enforce Cognito JWT + `ownerId` checks, emails contain zero tracking pixels, and token rows expire after 30 days via TTL (`docs/privacy.md`).

## 30-second interview pitch (Phase 7)
> "WaitLess notifies visitors through in-browser turn alerts, printable A4 QR join posters, and an event-driven AWS pipeline. `TokensTable` streams trigger an idempotent SES notifier Lambda with atomic DynamoDB conditional flags and an SQS dead-letter queue, while an EventBridge Scheduler Lambda scans only `OPEN` queues via a `status-index` GSI to auto-skip no-shows cleanly after their grace window."
