# Phase 6 â€” Real-Time Updates (WebSocket)

**Goal:** Replace "ask every 5 seconds" with "the server tells you instantly". Visitor pages, the staff panel and the TV board update the moment something changes.
**You (the Owner) will learn:** WebSockets, API Gateway WebSocket APIs, connection management, broadcasting, reconnection with backoff, graceful fallback.
**Needs AWS?** Yes.
**Explanation file to maintain:** `docs/learn/phase-06-realtime.md`

> Important: polling stays as a **fallback**. If the WebSocket fails, the app still works exactly like Phase 3â€“4.

---

## How it will work (explain this picture in the notes with a "walkie-talkie vs. phone call" comparison)
1. A page opens a WebSocket and sends `{"action":"subscribe","queueId":"..."}` (and/or `{"tokenId":"..."}` for a visitor).
2. The backend stores the **connectionId** â†’ what it subscribed to, in a connections table.
3. When staff change anything (call, complete, skip, join, cancel, pause...), the REST Lambda calls a **broadcaster** that pushes a tiny message to everyone subscribed to that queue.
4. Browsers receive `{"type":"queue_updated","queueId":"..."}` and refresh their data (or receive the new data directly).

---

## Part 6.1 â€” Design and connection storage

**Build:**
- `docs/architecture/realtime.md` + ADR `docs/decisions/003-websocket-vs-polling-vs-sse.md` (compare polling, SSE, WebSocket and why API Gateway WebSocket fits serverless).
- New DynamoDB table `WaitLess-connections`: PK `connectionId`, attributes `queueId`, optional `tokenId`, `ttl` (now + 2 hours). GSI `queue-index` (PK `queueId`) to find all listeners of a queue.
- Repository methods + tests (moto) for `add_connection`, `remove_connection`, `list_connections_for_queue`.

**Commit:** `feat(realtime): add connections table design and repository methods`

## Part 6.2 â€” WebSocket API in SAM and its Lambdas

**Build:**
- API Gateway **WebSocket API** with routes `$connect`, `$disconnect`, `subscribe`, `ping` (heartbeat) and a `$default` that returns a clear error.
- Handlers in `handlers/realtime.py`: validate messages (JSON shape, size limit), store/remove connections, allow only subscribing to queues that exist.
- **Least privilege:** only the functions that need it get `execute-api:ManageConnections`.
- Output the `wss://` URL from the stack.

**Done when:** `sam build` passes, handlers have unit tests with fake events.
**Commits:** `feat(infra): add websocket api and connection lambdas` â†’ `feat(realtime): handle connect, subscribe, ping and disconnect`

## Part 6.3 â€” Broadcaster

**Build:**
- `common/broadcast.py`: `notify_queue_changed(queue_id, reason)` that:
  - lists connections for the queue,
  - posts a **small** message via the `apigatewaymanagementapi` client (`post_to_connection`),
  - on `GoneException` (dead connection) deletes it from the table,
  - never throws into the main request (a failed broadcast must not fail "call next"; log it instead).
- Call it from every service action that changes the queue (join, call-next, start, complete, skip, recall, cancel, status change).
- **No personal data in messages** â€” only ids, status, position, now-serving code.
- Unit tests with a fake client (including the GoneException case). In local dev, use a no-op broadcaster.

**Done when:** a manual `wscat`/small script test shows messages arriving when you use the REST API.
**Commits:** `feat(realtime): add broadcaster with stale-connection cleanup` â†’ `feat(api): broadcast queue changes after every state change`

## Part 6.4 â€” Frontend realtime client

**Build:**
- `frontend/src/realtime/RealtimeClient.js`: connect, subscribe, **auto-reconnect with exponential backoff + jitter**, heartbeat every ~30s (API Gateway closes idle connections), clean shutdown, status events (`connecting`, `open`, `closed`).
- Update `useTokenStatus` (visitor) and the staff panel and board hooks: when the socket is `open` â†’ refresh on messages and slow polling to ~60s as a safety net; when not â†’ poll every 5s. Surface `connectionMode: "live" | "polling"` and show a small "â— Live" / "â—‹ Reconnecting" indicator in the UI.
- Tests with a fake WebSocket.

**Done when:** the visitor page changes within about a second of the staff clicking, in the cloud app.
**Commits:** `feat(frontend): add realtime client with reconnect and heartbeat` â†’ `feat(frontend): use realtime updates in visitor, staff and board hooks with polling fallback`

## Part 6.5 â€” Measure it (real numbers for your resume)

**Build:** `scripts/realtime_load_test.py` (or `.mjs`):
- Opens N WebSocket clients (start with 20, then 50 â€” stay inside free-tier limits and tell the Owner what's being used), subscribes them to a queue, triggers a change through the API, and measures **how long until each client receives the message**.
- Prints min / median / p95 / max latency and failures.
- Save the results to `docs/benchmarks/realtime.md` with the date, test size and your honest notes. **Do not invent or round up numbers.** These numbers may go on the Owner's resume.

**Commit:** `test: add realtime fan-out latency benchmark and results`

## Part 6.6 â€” Explanation

**Build:** complete `docs/learn/phase-06-realtime.md`.
**Commit:** `docs: add phase 6 explained notes`

---

## Phase 6 wrap-up
Tag `phase-6-complete`. Phase Report: show the latency table and a quick "live vs polling" demo steps.

## Seed interview questions
1. Polling vs WebSocket vs Server-Sent Events â€” differences and when to use each?
2. How does a WebSocket connection start? (HTTP upgrade, in simple words.)
3. API Gateway WebSocket doesn't keep a server for you â€” how do you know who to send a message to? (connectionId + table.)
4. What happens when a user's phone loses network? How does our client recover?
5. What is exponential backoff with jitter and why add randomness?
6. Why do we need a heartbeat/ping?
7. Why is there a TTL on connection records?
8. What is a `GoneException` and how do we handle it?
9. Why must a failed broadcast never fail the main request?
10. Why do we broadcast only tiny messages without personal data?
11. How would this design change with 100,000 simultaneous connections?
12. What do the p95 latency numbers mean? Why p95 instead of the average?
13. Why keep polling as a fallback?
