# Phase 6 — Real-Time Updates (Explained Simply)

> **Option A Status (ADR 004):** WebSocket infrastructure (SAM template, `realtime.py` handlers, `WebSocketBroadcaster`, and frontend `RealtimeClient.js`) is implemented and unit-tested with `moto` and mocked WebSockets. In local dev without `VITE_WS_URL`, the app automatically uses its polling fallback; live AWS `wss://` latency measurement awaits AWS deployment.

## The one-line summary
Instead of visitor phones asking "is it my turn yet?" every 5 seconds, a walkie-talkie channel (WebSocket) pushes a tiny "queue updated!" tap the moment staff click a button.

## Walkie-talkie vs. phone call (Polling vs. WebSocket)
- **Polling (Phase 3–4)** is like calling the clinic reception desk every 5 seconds to ask "Are you ready for me?" — even when nothing changed.
- **WebSocket (Phase 6)** is like keeping a two-way walkie-talkie open: you stay silent until reception clicks **Call next**, and they immediately radio `"queue_updated"` to everyone watching that queue. And if the walkie-talkie signal drops, WaitLess automatically falls back to calling every 5 seconds!

## Part 6.1 — Design and connection storage
### What we built (in simple words)
Because AWS Lambda sleeps between requests, it cannot remember open WebSocket browsers in its own memory. So we designed `waitless-connections`—a DynamoDB guestbook writing down each open browser's `connectionId` and which `queueId` it is watching, with a 2-hour auto-expire (`ttl`).

### How it works, step by step
1. `docs/decisions/005-websocket-vs-polling-vs-sse.md` explains why API Gateway WebSocket beats polling and SSE in a serverless stack.
2. `ConnectionRepository` defines `add_connection`, `remove_connection`, and `list_connections_for_queue`.
3. `DynamoConnectionRepository` queries `queue-index` by `queueId` so finding all listeners of one clinic never scans other clinics.

### Words you should know
- **Connection ID (`connectionId`)** — the unique address API Gateway assigns to one open WebSocket tab so the backend knows where to push updates.
- **TTL (2 hours)** — an automatic expiry timestamp cleaning up leftover connection rows if a phone loses signal without sending `$disconnect`.

### Where to find it in the code
- `docs/architecture/realtime.md` & `docs/decisions/005-websocket-vs-polling-vs-sse.md` — architecture diagram and ADR.
- `backend/src/waitless/repositories/connections.py` — `InMemoryConnectionRepository` & `DynamoConnectionRepository`.
- `backend/tests/test_connections_repository.py` — tests for both implementations via `moto`.


## Part 6.2 — WebSocket API in SAM and its Lambdas
### What we built (in simple words)
We added the WebSocket doorway (`WaitLessWebSocketApi`) in our AWS SAM blueprint and wrote the small Lambda handler (`handlers/realtime.py`) that answers when browsers connect, subscribe to a queue, send keep-alive pings, or hang up.

### How it works, step by step
1. `infra/template.yaml` defines `ConnectionsTable` (with DynamoDB TTL on `ttl` and GSI `queue-index`), `WaitLessWebSocketApi`, `RealtimeFunction`, and five routes: `$connect`, `$disconnect`, `subscribe`, `ping`, and `$default`.
2. When a browser connects with `?queueId=...` (and optional `tokenId=...`) or later sends `{"action":"subscribe","queueId":"..."}`, `handle_websocket_event` saves the `connectionId` in `ConnectionRepository`.
3. `ping` returns `{"type":"pong"}` immediately without waking DynamoDB, and `$disconnect` removes the `connectionId`.

### Words you should know
- **`$connect` / `$disconnect` / `$default`** — built-in API Gateway WebSocket route names for opening, closing, and unrecognised messages.
- **Route Selection Expression (`$request.body.action`)** — tells API Gateway which JSON field picks the route when a browser sends a WebSocket message.

### Where to find it in the code
- `infra/template.yaml` — `ConnectionsTable`, `WaitLessWebSocketApi`, `RealtimeFunction`, routes, and `WebSocketUrl` output.
- `backend/src/waitless/handlers/realtime.py` & `backend/tests/test_realtime_handlers.py` — WebSocket route handler and tests.
- `backend/src/waitless/common/wiring.py` — `get_connection_repository()`.


## Part 6.3 — Broadcaster
### What we built (in simple words)
Every time a queue changes (someone joins, gets called, starts serving, finishes, is skipped/recalled/cancelled, or staff pauses/updates the queue), the backend sends a tiny `{"type":"queue_updated","queueId":...,"reason":...}` tap to every open browser watching that queue—and removes dead connections automatically.

### How it works, step by step
1. `domain/broadcaster.py` defines the `Broadcaster` interface (`Protocol`) and `NoOpBroadcaster` so pure queue domain logic stays free of `boto3` imports.
2. `WebSocketBroadcaster` queries `ConnectionRepository` for everyone subscribed to `queueId` and posts the update via API Gateway's `apigatewaymanagementapi` (`post_to_connection`).
3. If AWS answers `GoneException` (HTTP 410 — the tab already closed), `WebSocketBroadcaster` deletes that dead `connectionId` from DynamoDB and moves on. Any error is logged and swallowed so a missed push never breaks **Join queue** or **Call next**.
4. In `infra/template.yaml`, `PublicApiFunction` and `StaffApiFunction` receive `WAITLESS_WS_ENDPOINT`, `ConnectionsTable` access, and `execute-api:ManageConnections`.

### Words you should know
- **`GoneException` (410)** — API Gateway's error meaning "this WebSocket tab disconnected earlier; stop messaging this `connectionId`."
- **Best-effort broadcast** — notifying listeners is a bonus speedup; if broadcasting fails, saving the queue token must still succeed.

### Where to find it in the code
- `backend/src/waitless/domain/broadcaster.py` & `backend/src/waitless/common/broadcast.py` — `Broadcaster` port and `WebSocketBroadcaster`.
- `backend/src/waitless/domain/service.py` — `_notify_queue_updated` called after every state change.
- `backend/tests/test_broadcaster.py` — tests for `GoneException` cleanup, zero PII payloads, and error tolerance.


## Part 6.4 — Frontend realtime client
### What we built (in simple words)
The browser now opens a WebSocket (`RealtimeClient`) whenever `VITE_WS_URL` is configured, keeps it alive with a 30-second `ping`, reconnects safely if Wi-Fi drops, and shows a clear status badge (`● Live`, `○ Reconnecting`, or `○ Polling`) on the visitor ticket, staff panel, and TV display board.

### How it works, step by step
1. `RealtimeClient.js` connects to `VITE_WS_URL?queueId=...` (plus optional `tokenId`), sends `{"action":"subscribe"}`, and sends `{"action":"ping"}` every 30s.
2. If the socket drops unexpectedly, it waits 1s -> 2s -> 4s ... capped at 30s, plus ±20% random jitter so thousands of phones don't reconnect at the exact same millisecond.
3. `useQueueRealtime` powers `useTokenStatus`, `useStaffQueue`, and `useBoardStatus`: when `● Live`, regular polling backs off to a 60s safety net; when `VITE_WS_URL` is absent or the socket is reconnecting, normal 4–5s polling takes over automatically.

### Words you should know
- **Exponential backoff with jitter** — doubling wait times after errors plus small randomness to avoid a thundering herd crashing a recovering server.
- **Safety-net poll (60s)** — a quiet backup refresh even when WebSockets are open, catching any rare missed message.

### Where to find it in the code
- `frontend/src/realtime/RealtimeClient.js` & `RealtimeClient.test.js` — socket client, backoff, heartbeat, and unit tests.
- `frontend/src/hooks/useQueueRealtime.js` — shared WebSocket + visibility-aware polling helper.
- `frontend/src/hooks/useTokenStatus.js`, `useStaffQueue.js`, `useBoardStatus.js` — hooks driving `TokenPage`, `StaffControlPanelPage`, and `DisplayBoardPage`.


## Part 6.5 — Measure it (latency benchmark)
### What we built (in simple words)
We created `scripts/realtime_load_test.py` to open N WebSocket connections to the same queue, make a real API update, and calculate min, median (p50), p95, and max fan-out latency. Because AWS deployment is pending under ADR 004, `docs/benchmarks/realtime.md` records the metric slots honestly as `[PENDING AWS DEPLOYMENT]` without fabricated timings.

### Words you should know
- **Fan-out latency** — total milliseconds from a queue change until every watching browser receives the WebSocket push.
- **p95 latency** — the speed met by 95% of deliveries, showing tail delays that averages hide.

### Where to find it in the code
- `scripts/realtime_load_test.py` & `backend/tests/test_realtime_load_test.py` — async fan-out script and percentile unit tests.
- `docs/benchmarks/realtime.md` — benchmark methodology and pending AWS measurement table.

## Interview Questions & Answers (Phase 6)

1. **Polling vs WebSocket vs Server-Sent Events (SSE) — differences and when to use each?**  
   Polling asks the server repeatedly on a timer (simple, works everywhere, higher idle traffic). SSE keeps a single HTTP response open for server-to-browser text pushes (great when no two-way messages are needed, HTTP-only). WebSocket upgrades once to a full two-way connection so either side can push anytime, and AWS API Gateway supports WebSockets natively for Lambda without holding servers running (`ADR 005`).

2. **How does a WebSocket connection start?**  
   The browser sends a normal HTTP `GET` request with headers asking to `Upgrade: websocket`. Once API Gateway accepts (`101 Switching Protocols`), the connection stays open as a lightweight persistent socket (`$connect`) until either side hangs up (`$disconnect`).

3. **API Gateway WebSocket doesn't keep a server for you — how do you know who to send a message to?**  
   API Gateway holds the physical TCP sockets for us and gives each browser a unique `connectionId`. On `$connect` or `subscribe`, `handlers/realtime.py` stores `(connectionId, queueId, ttl)` in DynamoDB (`waitless-connections`), and later `WebSocketBroadcaster` queries the `queue-index` GSI and posts to API Gateway's `@connections/{connectionId}` management URL.

4. **What happens when a user's phone loses network? How does our client recover?**  
   When the socket closes or times out, `RealtimeClient` switches status to `reconnecting` (shown as `○ Reconnecting`), keeps the hook's 4–5s HTTP polling active so updates are never missed offline, and retries opening the WebSocket with exponential backoff + jitter. Once reconnected (`onopen`), it resets backoff and re-sends `subscribe`.

5. **What is exponential backoff with jitter and why add randomness?**  
   Exponential backoff doubles the wait between failed retries (`1s -> 2s -> 4s ...` capped at `30s`) so a struggling backend isn't hammered continuously. Jitter adds randomness (±20%) so 500 phones disconnecting during a brief blip don't all wake up and reconnect on the exact same millisecond (preventing a "thundering herd").

6. **Why do we need a heartbeat / `ping`?**  
   API Gateway automatically closes idle WebSocket connections after 10 minutes with zero traffic. Sending `{"action":"ping"}` every 30 seconds keeps active tabs alive and detects dead connections quickly so the client can reconnect cleanly.

7. **Why is there a TTL on connection records?**  
   If a phone's battery dies or enters an elevator without sending a graceful TCP close (`$disconnect`), DynamoDB would keep orphan rows forever. Setting a 2-hour epoch `ttl` lets DynamoDB's built-in TTL reaper auto-delete abandoned connection records for free.

8. **What is a `GoneException` and how do we handle it?**  
   When `WebSocketBroadcaster` posts to an old `connectionId` whose socket already closed, API Gateway throws `GoneException` (HTTP 410). Our broadcaster catches it, immediately calls `remove_connection(connectionId)` to clean up DynamoDB, and continues notifying the rest of the subscribers.

9. **Why must a failed broadcast never fail the main request?**  
   Saving the visitor's ticket or calling the next patient in DynamoDB is the source of truth; pushing a WebSocket notification is an optimization. Because broadcasts run inside `try/except`, even an outage in the push path never rolls back or throws a `500` on **Join queue** or **Call next**, and clients still get updates via safety-net polling.

10. **Why do we broadcast only tiny messages without personal data?**  
    Sending only `{"type":"queue_updated","queueId":"...","reason":"..."}` protects visitor privacy (no names or emails ever leave over shared queue notifications), keeps payloads tiny to fit well inside WebSocket frame costs, and guarantees everyone fetches role-appropriate data over authenticated/public REST endpoints.

11. **How would this design change with 100,000 simultaneous connections?**  
    A single Lambda invocation looping sequentially over 100,000 HTTP `post_to_connection` calls would exceed Lambda's timeout. At that scale we'd publish one event to SNS/SQS or EventBridge per queue change and shard batches of ~100 connection IDs across parallel worker Lambdas (or shard connections into sub-topics / push notifications for mobile).

12. **What do the p95 latency numbers mean? Why p95 instead of the average?**  
    `p95` means 95 out of 100 clients receive the update at or faster than that time. Averages hide slow tail outliers (e.g., 95 people at 40ms and 5 stuck at 2,000ms look fine on a mean, whereas `p95` exposes the slow tail). In WaitLess's `docs/benchmarks/realtime.md`, live AWS numbers stay marked `[PENDING AWS DEPLOYMENT]` until a stack is deployed.

13. **Why keep polling as a fallback?**  
    Campus or hospital guest Wi-Fi networks sometimes block WebSockets or fail mid-visit, and local dev runs without `VITE_WS_URL`. Keeping `useVisibilityPolling` automatically handles both — using fast 4–5s polling when offline/polling and a quiet 60s safety check even when `● Live`.

## 30-second interview pitch (Phase 6)
> "WaitLess started with visibility-aware polling, then upgraded to serverless WebSockets on AWS API Gateway v2. Because Lambda functions don't hold open sockets, `$connect`, `subscribe`, and `$disconnect` store connection IDs with a 2-hour TTL in DynamoDB, and queue state changes push a privacy-safe `queue_updated` tap via `apigatewaymanagementapi`, cleaning up `GoneException` rows automatically. On the React client, `RealtimeClient` handles 30-second heartbeats and jittered exponential backoff reconnects while seamlessly falling back to polling whenever WebSockets aren't configured or drop."
