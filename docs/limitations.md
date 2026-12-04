# WaitLess — Known Limitations & How to Scale Beyond v1.0

An honest list of what WaitLess v1.0 deliberately does **not** do today and how each limitation would be resolved in a full commercial rollout.

| Limitation | Why It Exists in v1.0 | How to Address in Production |
| --- | --- | --- |
| **Live AWS Deployment Deferred (Option A)** | Active AWS account sign-in was unavailable (`ADR 004`), so `deploy.yml`, Cognito, SES, WebSocket URLs, and CloudWatch alarms are built and `moto`/YAML-tested rather than live-deployed. | Connect AWS account, follow `docs/deploy-oidc.md`, verify sender in SES, and push to `main` to deploy cleanly. |
| **No SMS / WhatsApp Notifications** | Automated SMS in India requires TRAI DLT entity/header/template registration and per-SMS carrier fees (`ADR 006`). | Integrate an approved DLT SMS vendor or WhatsApp Business API triggered from `NotifierFunction` cleanly behind a notification channel setting. |
| **SES Sandbox Mode** | New AWS accounts start in SES Sandbox and can only email explicitly verified addresses. | Verify a custom domain (`SPF` + `DKIM`), handle bounces cleanly, and request AWS SES Production Access. |
| **Single Queue Owner (No Multi-Staff Teams)** | Queues map to one `ownerId` (`Cognito sub`) to keep authorization simple and auditable. | Add a `QueueMemberships` mapping (`orgId` / `queueId` -> staff roles `ADMIN`, `DESK`) and verify membership in `StaffApiFunction`. |
| **Browser Alerts Stop When Tab/Browser Closes** | Uses Web Audio, `navigator.vibrate`, and standard `Notification` API without a Service Worker Web Push backend. | Add a Service Worker, VAPID key pair, and encrypted browser push subscriptions stored on the token. |
| **Multi-Day Analytics Scans Day Partitions On Demand** | Queries 1..14 `queueDay` partitions directly with a 30s in-Lambda cache; fast for clinic volumes, slower at 10k+ tokens/day. | Update pre-aggregated `STATS#queueId#YYYY-MM-DD` items in real time from the DynamoDB Stream consumer. |
| **Single AWS Region (`ap-south-1`)** | Minimizes complexity and stays inside student Free Tier constraints. | Enable DynamoDB Global Tables + multi-region CloudFront/API Gateway failover for multi-country clinics. |
| **Manual Open/Pause/Close Controls** | Intentionally avoids timed auto-closing so clinics running overtime don't cut off waiting patients. | Add an optional `closingTime` rule in `SweeperFunction` that stops *new* joins while allowing active tokens to finish. |
| **No Paid AWS WAF or CAPTCHA** | Kept off to avoid monthly WAF base fees (`~$5+/mo`) while still enforcing API route throttling (`5 req/s` on join) and `max_waiting`. | Attach AWS WAF rate-based rules or Cloudflare Turnstile/reCAPTCHA on `POST /queues/{queueId}/tokens` under heavy public abuse. |
