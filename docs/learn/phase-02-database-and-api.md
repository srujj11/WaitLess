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

## Part 2.2 — DynamoDB repository
### What we built (in simple words)
Remember the matching wall socket (`QueueRepository`) from Phase 1? Now we built the real cloud plug (`DynamoRepository`) using `boto3` so WaitLess can read and write queues, tokens, and daily ticket counters in DynamoDB. Even better, using `moto` (a fake AWS running locally in Python), we tested `DynamoRepository` with the exact same contract test suite as `InMemoryRepository` without creating any AWS account yet.

### How it works, step by step
1. `next_token_number()` runs `UpdateItem` with `ADD lastNumber :one` on `waitless-counters`, so concurrent join requests always get unique, sequential ticket numbers.
2. `save_token(..., expected_status=...)` sends a `ConditionExpression` (`#st = :expected`) so if two staff members click "Call next" on the same token, the second write fails cleanly with `ConflictError`.
3. Every number read back from DynamoDB (`Decimal`) is converted cleanly into a normal Python `int` at the repository boundary.
4. Every token item includes a `ttl` timestamp 30 days in the future so DynamoDB deletes old tokens automatically.

### Words you should know
- **`moto`** — a Python library that mimics AWS services in memory so tests run free and fast offline.
- **Conditional write** — a DynamoDB safety lock: "only overwrite this item if its status is still what I expect."
- **`Decimal` conversion** — `boto3` returns DynamoDB numbers as `Decimal` objects; converting them to `int` inside the repository keeps the rest of the app simple.

### Where to find it in the code
- `backend/src/waitless/repositories/dynamodb.py` — `DynamoRepository`.
- `backend/tests/test_dynamodb_repository.py` — contract tests, double-call race test, and `Decimal` round-trip test under `moto`.

## Part 2.3 — Handler toolkit
### What we built (in simple words)
An AWS Lambda function receives a raw dictionary called an `event` from API Gateway—like an envelope containing the web path, headers, and JSON message. Instead of repeating envelope-opening code inside every endpoint, we built a shared toolkit (`common/`): one helper opens the envelope and checks JSON size/format, one checks who is logged in, one translates Python errors into clean HTTP status codes (`400`, `401`, `403`, `404`, `409`, `429`, `500`), and one writes structured JSON logs without any personal info.

### How it works, step by step
1. `parse_event()` extracts HTTP method, path, path parameters, query string, headers, and JSON body (rejecting malformed or >32 KB bodies with `400`).
2. `handle_http()` answers `OPTIONS` CORS preflight automatically, calls the route handler, catches exceptions with `map_error_to_http()`, and logs `request_id`, `method`, `path`, `status`, and `duration_ms`.
3. `get_current_user()` reads `claims.sub` from API Gateway's JWT authorizer in `cognito` mode, or `X-Dev-User` when `AUTH_MODE=dev` locally.
4. `wire()` creates a `QueueService` plugged into either `InMemoryRepository` or `DynamoRepository` based on `STORAGE_BACKEND`.

### Words you should know
- **Lambda event** — the JSON dictionary API Gateway passes into your Lambda function describing an incoming HTTP request.
- **CORS (Cross-Origin Resource Sharing)** — browser security rules requiring the API to send `Access-Control-Allow-Origin` headers so a frontend at `localhost:5173` (or CloudFront) can call the API.

### Where to find it in the code
- `backend/src/waitless/common/http.py` — `parse_event`, `json_response`, `error_response`, `handle_http`.
- `backend/src/waitless/common/errors.py` — `UnauthorizedError` and `map_error_to_http`.
- `backend/src/waitless/common/auth.py` — `get_current_user`.
- `backend/src/waitless/common/logging.py` & `wiring.py` — JSON request logger and `wire()`.
- `backend/tests/test_handler_toolkit.py` — unit tests for parsing, error mapping, CORS, auth, and wiring.
