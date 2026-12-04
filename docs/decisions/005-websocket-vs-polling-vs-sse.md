# ADR 005: API Gateway WebSocket vs. Polling vs. Server-Sent Events (SSE)

## Context
Visitors, staff dashboards, and waiting-room TV boards need near-instant updates (<1–2s) when staff call or complete tokens, running inside our serverless AWS architecture.

## Options considered
1. **Short Polling (every 5 seconds)**
   - Simple HTTP `GET` requests, works everywhere, zero connection state.
   - Wastes requests when nothing changed and adds up to 5s of wait before seeing "It's your turn!".
2. **Server-Sent Events (SSE)**
   - Great for one-way server-to-browser streams on long-lived servers, but standard AWS API Gateway HTTP API + Lambda does not hold open persistent HTTP response streams cleanly without Lambda response-streaming limits.
3. **API Gateway WebSocket API + DynamoDB Connections Table**
   - Native serverless support (`$connect`, `$disconnect`, custom `subscribe`/`ping` routes) with zero idle servers.
   - Lambda stays stateless because active `connectionId` mappings live in DynamoDB (`waitless-connections`).

## Decision
Use **API Gateway WebSocket API** backed by `waitless-connections` for instant push notifications, while **keeping polling as an automatic fallback** (and default when `VITE_WS_URL` is unconfigured locally).

## Trade-offs
- **Gained:** Sub-second update notifications across phones, staff tablets, and lobby TVs without running any WebSocket server 24/7.
- **Given up:** Extra connection lifecycle plumbing (2h TTL, `30s` heartbeat pings, `GoneException` cleanup on dead sockets, and client exponential-backoff reconnect).
