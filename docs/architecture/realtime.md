# WaitLess — Real-Time WebSocket Architecture

## Overview
WaitLess replaces 5-second blind polling with instant push notifications whenever a queue changes, while keeping polling as an automatic fallback.

```mermaid
sequenceDiagram
  participant Client as Visitor / Staff / TV Board
  participant WS as API Gateway WebSocket
  participant RT as Lambda: realtime.py
  participant Conn as DynamoDB: connections
  participant API as Lambda: REST handlers
  participant Broad as common/broadcast.py

  Client->>WS: Connect + {"action":"subscribe","queueId":"demo-clinic"}
  WS->>RT: $connect / subscribe
  RT->>Conn: Put connectionId -> queueId (TTL +2h)
  API->>Broad: notify_queue_changed("demo-clinic", "call_next")
  Broad->>Conn: Query queue-index for queueId
  Broad->>WS: post_to_connection({"type":"queue_updated","queueId":"demo-clinic"})
  WS-->>Client: Push {"type":"queue_updated",...}
  Client->>API: Refresh token / queue state
```

## Connections Table (`waitless-connections`)
- **Primary Key:** `connectionId` (String)
- **GSI `queue-index`:** Partition Key `queueId` (String)
- **Attributes:** `connectionId`, `queueId`, `tokenId` (optional), `ttl` (Unix epoch = `now + 2 hours`)

## Payload Privacy
Broadcast messages carry only `{"type": "queue_updated", "queueId": "...", "reason": "..."}` — **never** visitor names, emails, or personal data.
