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
