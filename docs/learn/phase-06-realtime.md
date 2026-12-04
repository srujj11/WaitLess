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