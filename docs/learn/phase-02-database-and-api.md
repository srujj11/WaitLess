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

## Part 2.4 — Public endpoints (visitor side)
### What we built (in simple words)
Visitors do not create accounts—they simply scan a QR code or open a link. We built the four public API routes (`GET /queues/{queueId}`, `POST /queues/{queueId}/tokens`, `GET /tokens/{tokenId}`, `POST /tokens/{tokenId}/cancel`) and added support for an `Idempotency-Key` header so if a visitor taps "Join" twice on a shaky phone connection, they still get only one ticket.

### How it works, step by step
1. `GET /queues/{queueId}` returns public queue info (`nowServing`, `nextUp` codes, `waitingCount`, ETA) and never includes any visitor's name or email.
2. `POST /queues/{queueId}/tokens` checks `Idempotency-Key` first; if seen before, it returns the existing token (`200`) instead of minting a duplicate (`201`).
3. `GET /tokens/{tokenId}` returns live position, ETA, and `isYourTurn` without exposing the visitor's email.
4. `POST /tokens/{tokenId}/cancel` lets the visitor leave the queue, returning `409` if already cancelled or completed.

### Words you should know
- **Idempotency** — repeating the exact same request multiple times produces the same result as running it once (no duplicate tickets on double-tap).
- **Serializer** — a helper that converts internal Python dataclasses into clean camelCase JSON dictionaries for the web frontend.

### Where to find it in the code
- `backend/src/waitless/handlers/public.py` — `route_public_request()` and `lambda_handler()`.
- `backend/src/waitless/common/serializers.py` — JSON payload formatters.
- `backend/tests/test_public_handlers.py` — visitor flow, idempotency, privacy, and error tests.

## Part 2.5 — Staff endpoints
### What we built (in simple words)
Staff members need a private control desk to create queues, open/pause/close them, view today's visitor list, and call or complete tokens. We added 10 authenticated staff API routes in `handlers/staff.py`. Every single one checks *who* is calling (`401` if not logged in) and *whether they own that queue* (`403` if another staff member owns it).

### How it works, step by step
1. `get_current_user(req.raw_event)` runs at the top of `route_staff_request()`, rejecting unauthenticated requests with `401`.
2. Queue management routes (`POST /queues`, `GET /my/queues`, `PATCH /queues/{queueId}`, `GET /queues/{queueId}/tokens`, `GET /queues/{queueId}/summary`) let owners configure queues and view today's visitors.
3. Token action routes (`POST /queues/{queueId}/call-next`, plus `start`, `complete`, `skip`, `recall` on `/tokens/{tokenId}/...`) delegate directly to `QueueService`, returning `403` to non-owners and `409` on invalid state transitions.

### Words you should know
- **Authentication vs. Authorization** — Authentication (`401`) checks *who you are*; Authorization (`403`) checks *whether you are allowed to touch this queue*.
- **Route dispatch table** — mapping `start`, `complete`, `skip`, and `recall` through a dictionary avoids four nearly identical blocks of code.

### Where to find it in the code
- `backend/src/waitless/handlers/staff.py` — `route_staff_request()` and `lambda_handler()`.
- `backend/tests/test_staff_handlers.py` — tests covering all 10 routes, `401` unauthenticated, `403` wrong owner, and `409` invalid transitions.

## Part 2.6 — Local dev server
### What we built (in simple words)
To build and test the frontend without creating any AWS account yet, we built a lightweight local API server (`backend/dev_server.py`) using only Python's built-in `http.server`. When you run `npm run dev:backend`, it starts on `http://localhost:8000`, creates a demo clinic queue (`demo-clinic`) with 3 starter tokens, and forwards every browser request into our real Lambda handlers.

### How it works, step by step
1. `dev_server.py` defaults to `STORAGE_BACKEND=memory`, `AUTH_MODE=dev`, and `CORS_ORIGIN=http://localhost:5173`.
2. `--seed` runs `seed_demo_data()` to create `demo-clinic` ("City Clinic — Dr. Rao", owner `dev-staff-1`) with tokens `A-001`, `A-002`, and priority `A-003`.
3. `WaitLessRequestHandler` wraps each HTTP request into an API Gateway v2 event dictionary and passes it to `public_handler` or `staff_handler`—exercising the exact same code that runs on AWS Lambda.

### Words you should know
- **API Gateway event adapter** — translating a standard HTTP request (`method`, `path`, `headers`, `body`) into the JSON shape AWS Lambda expects.
- **Seed data** — sample starting records loaded automatically in dev mode so you can test right away without creating a queue manually every time.

### Where to find it in the code
- `backend/dev_server.py` — local `ThreadingHTTPServer` and `seed_demo_data()`.
- `package.json` — `npm run dev:backend` shortcut running `dev_server.py --seed`.
- `backend/tests/test_dev_server.py` — live HTTP integration test against `dev_server.py`.

## Part 2.7 — API docs + explanation
### What we built (in simple words)
We wrote a complete menu (`docs/api.md`) showing every public and staff URL, the exact JSON sent and received, error codes, and copy-paste `curl` commands anyone can run against `npm run dev:backend`.

### How it works, step by step
1. `docs/api.md` documents all 4 public endpoints and 10 staff endpoints along with authentication modes (`X-Dev-User` locally vs. Cognito JWT in production).
2. Every error response uses a predictable shape: `{"error": {"code": "...", "message": "..."}}`.

### Words you should know
- **REST-style API** — organizing web endpoints around resources (`/queues/{queueId}`, `/tokens/{tokenId}`) and HTTP verbs (`GET`, `POST`, `PATCH`).

### Where to find it in the code
- `docs/api.md` — full endpoint reference with `curl` examples.

---

## Interview questions & simple answers

### Q1. Why DynamoDB here, when a traditional project uses MySQL? When would MySQL be the better choice? *(About our project)*
**Answer:** WaitLess looks up items by exact keys (`queueId`, `queueDay`, or `tokenId`) and needs bursty morning scaling with zero idle server cost—which fits on-demand DynamoDB (`ap-south-1`). MySQL would be better if we needed complex multi-table SQL joins, ad-hoc reporting queries across arbitrary columns, or multi-row ACID transactions across many tables.

### Q2. What are a partition key and a sort key? What are ours and why? *(About our project)*
**Answer:** The partition key decides which storage bucket an item lives in, and the sort key orders items inside that bucket. In `waitless-tokens`, our partition key is `queueDay` (`"{queueId}#{YYYY-MM-DD}"`) and our sort key is `number` (`1, 2, 3...`), so each queue's daily tokens stay cleanly grouped and sorted by ticket number without scanning old days.

### Q3. How do you generate unique, in-order token numbers when many people join at the same time? *(About our project)*
**Answer:** `DynamoRepository.next_token_number()` runs `UpdateItem` with `ADD lastNumber :one` and `ReturnValues="UPDATED_NEW"` on `waitless-counters`. DynamoDB executes that increment atomically on the server, so even 50 simultaneous visitors get `1, 2, 3...` with zero duplicates.

### Q4. What is a race condition? Show where one could happen in our project and how we prevent it. *(What if / scenario)*
**Answer:** A race condition happens when two requests read the same state and try to act on it at the same time—like two receptionists clicking "Call next" when `A-001` is `WAITING`. In WaitLess, `save_token(..., expected_status=TokenStatus.WAITING)` uses a DynamoDB `ConditionExpression`; the first staff member succeeds, and the second gets `ConflictError` (`409`) instead of double-calling `A-001`.

### Q5. What is a conditional write? *(Concept)*
**Answer:** A conditional write tells the database: "only save this update if a rule about the current item is still true" (in our code, `attribute_exists(queueDay) AND #st = :expected`). If someone else changed the item first, DynamoDB rejects the write with `ConditionalCheckFailedException`.

### Q6. Why Query instead of Scan? *(Concept)*
**Answer:** `Query` jumps straight to one partition (`queueDay = "demo-clinic#2026-12-02"`), reading only today's tokens for that clinic. `Scan` reads every single item in the entire table across all clinics and all days, which becomes slow and expensive as data grows.

### Q7. What is a GSI (secondary index) and why do we need one for `tokenId`? *(About our project)*
**Answer:** A Global Secondary Index (GSI) maintains a second lookup map on a table using a different key. When a visitor opens `/tokens/{tokenId}`, they only have `tokenId`—not `queueDay` or `number`—so `tokenId-index` lets `get_token()` find their ticket directly without a table `Scan`.

### Q8. What happens inside a Lambda handler when an API request arrives? What is an "event"? *(Concept)*
**Answer:** API Gateway packages the incoming HTTP method, path, headers, query parameters, and body into a JSON dictionary called an `event` and passes it to `lambda_handler(event, context)`. Our `parse_event()` validates it, routes to `QueueService`, and returns `{"statusCode", "headers", "body"}`.

### Q9. Explain HTTP status codes 200, 201, 400, 401, 403, 404, 409, 429, 500 using our API as examples. *(About our project)*
**Answer:** `200` is success (`GET /queues/{id}` or idempotent replay), `201` is created (`POST /queues/{id}/tokens` or `POST /queues`), `400` is invalid input/JSON, `401` is missing auth (`GET /my/queues` with no header/JWT), `403` is valid login on someone else's queue, `404` is unknown queue/token, `409` is paused queue or invalid state transition/conflict, `429` is queue full (`maxWaiting`), and `500` is an unexpected internal error.

### Q10. What is CORS and why does the browser care? *(Concept)*
**Answer:** CORS (Cross-Origin Resource Sharing) is a browser security rule that blocks a webpage on one origin (like `http://localhost:5173`) from reading API responses from another origin (`http://localhost:8000` or API Gateway) unless the server explicitly returns `Access-Control-Allow-Origin` and handles `OPTIONS` preflight requests.

### Q11. What is idempotency? Why does the join endpoint accept an idempotency key? *(About our project)*
**Answer:** Idempotency means performing an operation multiple times with the same key creates only one effect. If a visitor taps "Join" twice on slow mobile data, `POST /queues/{id}/tokens` sends the same `Idempotency-Key`, finds the saved `tokenId` in `waitless-counters`, and returns the existing token instead of issuing two tickets.

### Q12. How can the frontend developer work before any cloud exists? *(About our project)*
**Answer:** Running `npm run dev:backend` starts `backend/dev_server.py --seed`, which adapts local HTTP requests into API Gateway v2 events and runs the real Lambda handlers against `InMemoryRepository` with `AUTH_MODE=dev` and `demo-clinic` pre-seeded.

### Q13. Why do the Lambda handlers never reveal other visitors' names? *(What if / scenario)*
**Answer:** Public queue status (`GET /queues/{queueId}`) is visible to anyone scanning a QR code or looking at a waiting-room TV. Returning only `nowServing` and `nextUp` token codes protects patient/visitor privacy while still showing live queue progress.

---

## 30-second pitch for this phase
> "In Phase 2, I designed WaitLess's three-table DynamoDB schema with zero hot-path table scans, implemented `DynamoRepository` with atomic daily counters and conditional writes to prevent double-calling races, and verified it against the exact same repository contract test suite using `moto`. I built 14 REST endpoints across public and authenticated staff Lambda handlers with idempotent joins, structured JSON logging, and a standard-library `dev_server.py` so the frontend works locally with no AWS account."
