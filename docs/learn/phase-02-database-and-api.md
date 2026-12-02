# Phase 2 — Database & API (Explained Simply)

## The one-line summary
We connect our pure-Python queue brain to real DynamoDB database tables, wrap it in web API endpoints for visitors and staff, and run a local server so everything works without an AWS account yet.

## Part 2.1 — Data model design
### What we built (in simple words)
Think of DynamoDB as a giant, super-fast set of labelled filing cabinets. Unlike a SQL spreadsheet where you search everything later, DynamoDB works best when you label each drawer by the exact question you want to ask. Before writing any database code, we designed three tables (`waitless-queues`, `waitless-tokens`, `waitless-counters`) and wrote down which drawer every API endpoint opens.

### How it works, step by step
1. `waitless-queues` stores each clinic/counter by `queueId`, plus an `owner-index` so staff can quickly list "my queues".
2. `waitless-tokens` uses `queueDay` (`"q-1#2026-12-02"`) as the Partition Key and `number` (`1, 2, 3...`) as the Sort Key—so every new local day automatically starts a clean drawer ordered by ticket number, and old records auto-expire after 30 days via `ttl`.
3. A `tokenId-index` lets a visitor open `/t/<tokenId>` directly without knowing the date.
4. `waitless-counters` increments `lastNumber` atomically per day and stores short-lived `Idempotency-Key` records so double-taps don't create duplicate tokens.

### Words you should know
- **Partition Key (PK) & Sort Key (SK)** — PK picks which drawer a record lives in; SK orders items inside that drawer (`1, 2, 3...`).
- **GSI (Global Secondary Index)** — an extra sorted copy of a table so you can look up items by another field (like `tokenId` or `ownerId`) without reading every row.
- **Query vs. Scan** — `Query` opens one specific drawer (`queueDay`); `Scan` reads the entire cabinet (slow and expensive, so we avoid it on hot paths).

### Where to find it in the code
- `docs/architecture/data-model.md` — full table schemas and access-patterns table.
- `docs/decisions/003-dynamodb-design.md` — ADR explaining why we chose three named tables over single-table design.
