# ADR 006: Notification Channels (In-Browser Alerts + Email via SES, Not SMS)

- **Status:** Accepted
- **Date:** 2026-12-04

## Context
Visitors joining a WaitLess queue should get timely reminders when their turn is near (e.g., 3 people ahead) and immediately when called.

## Decision
Use **in-browser alerts** (Notification API + sound + vibration + banner fallback) combined with **transactional email via Amazon SES**, and **do not** integrate Indian SMS gateways.

## Why Not SMS?
Sending automated transactional SMS in India requires **TRAI DLT (Distributed Ledger Technology) entity registration, header approval, and pre-registered message templates**, plus per-message carrier charges. That compliance workflow and recurring spend are outside the scope of a solo student portfolio project.

## Consequences
- **Pros:** Zero DLT registration barriers, free-tier compatible with Amazon SES (under Option A, live SES sending awaits AWS sign-in and identity verification per ADR 004), and works across phones and laptops with no app install.
- **Cons:** Visitors without an email address only receive alerts while the browser tab stays open (or in background); closing the browser stops Notification API/sound alerts because we do not run a Web Push VAPID service yet.
