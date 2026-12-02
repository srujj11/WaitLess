# Phase 2 â€” Database & API (still local)

**Goal:** Turn the brain into a real backend: a DynamoDB storage layer, Lambda-style API handlers, and a **local dev server** so the frontend can be built without any cloud account.
**You (the Owner) will learn:** DynamoDB design, atomic counters, race conditions, REST API design, Lambda handlers, CORS, idempotency.
**Needs AWS?** No â€” DynamoDB is tested with `moto` (a fake AWS), and the local server uses the in-memory repository.
**Explanation file to maintain:** `docs/learn/phase-02-database-and-api.md`

---

## Part 2.1 â€” Data model design (write before coding)

**Build:** `docs/architecture/data-model.md` + ADR `docs/decisions/002-dynamodb-design.md`.

Suggested design (you may improve it, but explain why in the ADR):
- **`WaitLess-queues`**: PK `queueId`. GSI `owner-index` (PK `ownerId`) to list "my queues".
- **`WaitLess-tokens`**: PK `queueDay` (= `"{queueId}#{YYYY-MM-DD}"`), SK `number` (Number). GSI `tokenId-index` (PK `tokenId`) so a visitor can look up their token directly. Attribute `ttl` (epoch seconds, now + 30 days) for auto-delete.
- **`WaitLess-counters`** (or counter items inside the queues table): key `queueDay`, attribute `lastNumber`, incremented atomically using `UpdateItem ... ADD lastNumber :one` with `ReturnValues=UPDATED_NEW`.
- Explain in simple words: why a new day = a new partition = automatic daily reset; why we always **Query** (never Scan) on hot paths; the access patterns table (every API call â†’ which table/index/query).

**Done when:** the doc lists every access pattern from Phase 1's service methods.
**Commit:** `docs(architecture): design dynamodb tables and access patterns`

## Part 2.2 â€” DynamoDB repository

**Build:** `repositories/dynamodb.py` â€” `DynamoRepository` implementing the **same contract** as the in-memory repository. Table names come from environment variables.
- Run the shared `repository_contract` tests against **both** repositories (moto for DynamoDB).
- Use **conditional writes** for state changes: `ConditionExpression` like `#status = :expected` so two simultaneous "call next" requests cannot give the same token to two people. Surface a failed condition as a clean `ConflictError` (HTTP 409 later).
- Handle DynamoDB number types (`Decimal`) cleanly at the boundary.

**Done when:** contract tests pass for both repos; a test proves a second conditional update on the same token fails.
**Commits:** `feat(repo): add dynamodb repository with atomic token counter` â†’ `test(repo): prove conditional writes prevent double calling`

## Part 2.3 â€” Handler toolkit

**Build:** `common/` helpers used by every Lambda:
- `http.py`: parse an **API Gateway HTTP API v2** event (method, path params, query, JSON body, headers), build JSON responses with CORS headers.
- `errors.py` â†’ map domain errors to HTTP: validation 400, auth 401/403, not found 404, conflict/invalid transition 409, queue full 429 or 409 (choose + document), unexpected 500 (never leak internals).
- `logging.py`: structured JSON logs with a request id (no personal data).
- `auth.py`: `get_current_user(event)` reads `requestContext.authorizer.jwt.claims.sub` (real mode). In **local dev mode** (env `AUTH_MODE=dev`) it accepts header `X-Dev-User: <id>` instead.
- A small `wire()` function that builds the `QueueService` with the right repository (memory vs DynamoDB) from environment variables.

**Done when:** unit tests for parsing, error mapping and auth helper pass.
**Commit:** `feat(api): add http, error, auth and logging helpers for lambdas`

## Part 2.4 â€” Public endpoints (visitor side)

**Build:** `handlers/public.py` with functions and tests (call handlers with fake events):
| Method & path | Purpose |
|---|---|
| `GET /queues/{queueId}` | Public queue info: name, org, status, now serving, waiting count, average wait |
| `POST /queues/{queueId}/tokens` | Join the queue (body: name, optional email, isPriority) â†’ returns token + position |
| `GET /tokens/{tokenId}` | Token status: state, position, ETA, "your turn" |
| `POST /tokens/{tokenId}/cancel` | Visitor cancels their token |
- Support an optional `Idempotency-Key` header on join, so a double-tap or retry doesn't create two tokens (store the key â†’ tokenId for a short time). Explain why in the notes.
- Never return other visitors' names or emails.

**Done when:** every endpoint has success + failure tests (bad JSON, unknown id, closed queue, double cancel).
**Commit:** `feat(api): add public queue and token endpoints`

## Part 2.5 â€” Staff endpoints

**Build:** `handlers/staff.py` (all require a user; check ownership of the queue):
| Method & path | Purpose |
|---|---|
| `POST /queues` | Create a queue |
| `GET /my/queues` | List queues I own |
| `PATCH /queues/{queueId}` | Edit settings / set status (open, pause, close) |
| `GET /queues/{queueId}/tokens` | Today's tokens (staff view, with names) |
| `GET /queues/{queueId}/summary` | Today's summary numbers |
| `POST /queues/{queueId}/call-next` | Call next waiting token |
| `POST /tokens/{tokenId}/start` | Start serving |
| `POST /tokens/{tokenId}/complete` | Complete |
| `POST /tokens/{tokenId}/skip` | Skip (no-show) |
| `POST /tokens/{tokenId}/recall` | Call a skipped token again |

**Done when:** tests prove a staff user cannot touch another owner's queue (403) and that unauthenticated calls get 401.
**Commits:** `feat(api): add staff queue management endpoints` â†’ `feat(api): add staff token action endpoints`

## Part 2.6 â€” Local dev server

**Build:** `backend/dev_server.py` using only the Python standard library (`http.server`):
- Maps routes to the handler functions by building fake API Gateway events (so we exercise the **real** handler code).
- Uses the in-memory repository, `AUTH_MODE=dev`, CORS enabled for `http://localhost:5173`.
- `--seed` option creates a demo queue ("City Clinic â€“ Dr. Rao", prefix `A`) with a demo staff user `dev-staff-1` and a few tokens.
- Wire `npm run dev:backend` at the repo root.

**Done when:** `curl http://localhost:8000/queues/<demo-id>` works and a full join â†’ call â†’ start â†’ complete flow works with curl.
**Commit:** `feat(backend): add local dev server with seed data`

## Part 2.7 â€” API docs + explanation

**Build:**
- `docs/api.md`: each endpoint with example `curl` commands, request/response JSON, and error codes.
- Complete `docs/learn/phase-02-database-and-api.md`.

**Commits:** `docs(api): document all endpoints with curl examples` â†’ `docs: add phase 2 explained notes`

---

## Phase 2 wrap-up
Tag `phase-2-complete`. Phase Report must include a copy-paste curl walkthrough the Owner can run.

## Seed interview questions
1. Why DynamoDB here, when your earlier project used MySQL? When would MySQL be the better choice?
2. What are a partition key and a sort key? What are ours and why?
3. How do you generate unique, in-order token numbers when many people join at the same time?
4. What is a race condition? Show where one could happen in our project and how we prevent it.
5. What is a conditional write?
6. Why Query instead of Scan?
7. What is a GSI (secondary index) and why do we need one for `tokenId`?
8. What happens inside a Lambda handler when an API request arrives? What is an "event"?
9. Explain HTTP status codes 200, 201, 400, 401, 403, 404, 409, 429, 500 using our API as examples.
10. What is CORS and why does the browser care?
11. What is idempotency? Why does the join endpoint accept an idempotency key?
12. How can the frontend developer work before any cloud exists? (Local dev server + in-memory repo.)
13. Why do the Lambda handlers never reveal other visitors' names?
