# Phase 7 â€” Notifications, QR Poster & Automation

**Goal:** Make the product feel complete: tell visitors when their turn is near, make joining effortless with a printable QR poster, and automatically skip no-shows.
**You (the Owner) will learn:** event-driven architecture (DynamoDB Streams), email with SES, scheduled jobs (EventBridge), TTL cleanup, browser notification APIs.
**Needs AWS?** Yes.
**Explanation file to maintain:** `docs/learn/phase-07-notifications-and-automation.md`

> Note for the notes: SMS in India needs DLT registration, which is out of scope for a student project. We use **in-browser alerts + email**. Mention this honestly as a design decision (ADR `004-notification-channels.md`).

---

## Part 7.1 â€” Browser alerts (sound, vibration, notification)

**Build:**
- Hook `useTurnAlerts(tokenStatus)`: triggers when the position drops to a configurable threshold (default **3 people ahead**) and when the token becomes **CALLED**.
- Uses the browser **Notification API** (ask permission only after the user taps "Alert me", never on page load), a short sound, and `navigator.vibrate` where supported. Fall back to an on-screen banner + page-title flash if permission is denied.
- Add a settings toggle on the token page; remember choice in `localStorage`.
- Document the limitation clearly: without Web Push, alerts work while the page is open/in background tabs, not when the browser is fully closed.

**Done when:** tests for the threshold logic (fires once, not on every refresh).
**Commit:** `feat(frontend): add turn alerts with notification, sound and vibration`

## Part 7.2 â€” Email notifications with SES (event-driven)

**Build:**
- ðŸ‘¤ USER ACTION: in SES (`ap-south-1`), verify the Owner's sender email. Explain **SES sandbox**: can only send to verified addresses until production access is requested â€” fine for a demo; the Owner verifies their own test email address(es).
- Enable **DynamoDB Streams** on the tokens table. New Lambda `handlers/notifier.py` subscribed to the stream:
  - When a token changes to **CALLED** and has an email â†’ send "It's your turn at <queue name>".
  - When tokens ahead drops to the threshold â†’ send "Almost your turn". (Compute using the service; keep it idempotent: store `notifiedNear` / `notifiedCalled` flags on the token so retries don't send duplicates.)
- Plain, short email templates (text + simple HTML). No tracking pixels. Include the token link.
- Least-privilege IAM: `ses:SendEmail` only from the verified identity.
- Tests with a fake SES client. Handle failures gracefully (log, don't crash the stream; configure a small retry limit and an on-failure destination/DLQ if easy).

**Done when:** with a verified test email, joining and being called sends real emails.
**Commits:** `feat(infra): enable dynamodb stream and add notifier lambda with ses permissions` â†’ `feat(notify): send idempotent called and almost-your-turn emails`

## Part 7.3 â€” QR code poster

**Build:**
- Staff page `/staff/queues/:queueId/poster`: generates a QR code (`qrcode.react` or similar) for the public join link `/q/:queueId`, with queue name, org name, "Scan to join the queue â€” no app needed", and the short code as a fallback.
- **Print stylesheet** (A4/A5), "Print" and "Download PNG" buttons.
- Explain in the notes: a QR code is just a web address drawn as a square.

**Done when:** printing preview looks clean; scanning with a phone opens the join page of the live app.
**Commit:** `feat(frontend): add printable qr poster for joining a queue`

## Part 7.4 â€” Auto no-show sweeper

**Build:**
- Lambda `handlers/sweeper.py` run by **EventBridge Scheduler** every minute (or 2 minutes). For each **OPEN** queue (found via the queues table, *not* a table Scan of tokens), fetch today's `CALLED` tokens; if `now - called_at > grace_minutes` â†’ mark `SKIPPED` using the same service (conditional write) and broadcast.
- Must be **safe to run twice at the same time** (idempotent) and must not touch tokens staff just changed.
- Unit tests with the fake clock: exactly at the limit, just over, already served, queue paused.
- Mention cost: 1 invocation/minute is well inside the free tier â€” verify the current numbers.

**Done when:** call a token, wait past the grace time, see it auto-skipped on all screens.
**Commits:** `feat(infra): add eventbridge schedule and sweeper lambda` â†’ `feat(api): auto-skip called tokens after grace period`

## Part 7.5 â€” Cleanup and data lifecycle

**Build:**
- Confirm **TTL** is enabled and working on tokens (30 days) and connections (2 hours); document how long TTL deletion can lag (it isn't instant).
- Optionally auto-close queues at a configured closing time (small extension of the sweeper; skip if it makes it complicated â€” your call, write the reason in the notes).
- Write `docs/privacy.md`: what personal data we store, for how long, who can see it, how it is deleted.

**Commits:** `chore(infra): verify ttl settings for tokens and connections` â†’ `docs: add privacy and data retention notes`

## Part 7.6 â€” Explanation

**Build:** complete `docs/learn/phase-07-notifications-and-automation.md`.
**Commit:** `docs: add phase 7 explained notes`

---

## Phase 7 wrap-up
Tag `phase-7-complete`. Phase Report: show how to demo (a) alert on phone, (b) email, (c) QR scan, (d) no-show auto-skip.

## Seed interview questions
1. What is event-driven architecture? Where do we use it?
2. What are DynamoDB Streams and why use them here instead of sending the email inside the "call next" request?
3. What is the SES sandbox? How would you go to production?
4. Why didn't we use SMS? What would be needed in India?
5. What does "idempotent" mean? How do we avoid sending two emails for the same event?
6. What is EventBridge Scheduler? How is it different from a cron job on a server?
7. Why does the sweeper loop over open queues instead of scanning all tokens?
8. What happens if the sweeper runs twice at once?
9. Why must the browser notification permission be asked only after a user action?
10. What are the limits of browser notifications without Web Push?
11. What is TTL in DynamoDB? Is deletion exact?
12. How does a QR code work?
13. What personal data do you store and how do you protect it?
