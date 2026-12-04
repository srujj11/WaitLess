# WaitLess — Architecture Overview (Final)

WaitLess is a serverless Virtual Queue & Token System serving three lightweight browser views with no mobile app download:
- **Visitor Web App (`/q/:queueId`, `/t/:tokenId`):** Scan a QR poster or open a link, receive a numbered ticket (`A-004`), track live position & ETA, receive browser alerts, or cancel.
- **Staff Dashboard (`/staff/...`):** Cognito-authenticated console to manage queues, call next (`priority`-first), start/complete/skip/recall tokens, print A4 QR posters, and inspect multi-day analytics.
- **TV Display Board (`/board/:queueId`):** Public high-contrast screen showing `NOW SERVING` and upcoming token codes with zero visitor names or emails.

---

## 1. System Component Diagram

```mermaid
flowchart LR
  Visitor[Visitor Phone] --> CF[CloudFront + OAC + S3<br/>React SPA + Security Headers]
  Staff[Staff Browser] --> CF
  Board[TV Display Board] --> CF

  Visitor -->|HTTPS + Rate Limit| API[API Gateway HTTP API v2]
  Staff -->|HTTPS + Cognito JWT| API
  Cognito[Amazon Cognito<br/>StaffUserPool] -.->|JWT Validation| API

  API --> PubFn[Lambda: PublicApiFunction]
  API --> StaffFn[Lambda: StaffApiFunction]

  Visitor -.->|WSS| WS[API Gateway WebSocket API]
  Staff -.->|WSS| WS
  Board -.->|WSS| WS
  WS --> RtFn[Lambda: RealtimeFunction]

  PubFn & StaffFn -->|queue_updated push| WS
  PubFn & StaffFn --> DDB[(DynamoDB<br/>Queues / Tokens / Counters / Connections)]
  RtFn --> DDB

  DDB -->|Tokens Stream| NotifFn[Lambda: NotifierFunction] --> SES[Amazon SES Email]
  NotifFn -.->|After 2 retries| DLQ[SQS Notifier DLQ]
  EB[EventBridge ScheduleV2 rate 1m] --> SweepFn[Lambda: SweeperFunction] --> DDB
  SweepFn -->|token_auto_skipped| WS

  PubFn & StaffFn & RtFn & NotifFn & SweepFn --> CW[CloudWatch Logs 14d + Dashboard + 5 Alarms -> SNS]
```

## 2. Core Request Flows

### Flow A: Visitor Joins Queue (`POST /queues/{queueId}/tokens`)
1. Browser sends optional `Idempotency-Key`, `visitorName`, optional `visitorEmail`, and `isPriority`.
2. Route-level API throttling (`5 req/s`, burst `10`) protects against join spam.
3. `PublicApiFunction` checks `CountersTable` (`IDEM#queueId#key`) for an existing retry key.
4. `QueueService.join_queue` verifies `queue.status == OPEN` and waiting count < `max_waiting`, atomically increments `CountersTable` (`ADD lastNumber :one`), persists the `Token` with 30-day `ttl` to `TokensTable`, and returns position + rolling-median ETA.
5. `WebSocketBroadcaster` queries `ConnectionsTable` (`queue-index`) and pushes `{"type":"queue_updated","queueId":...,"reason":"token_joined"}` (zero PII) to active viewers, removing any `GoneException` connections.

### Flow B: Staff Calls Next (`POST /queues/{queueId}/call-next`)
1. API Gateway verifies the Cognito JWT before `StaffApiFunction` executes; handler confirms `queue.ownerId == callerSub`.
2. `QueueService.call_next` confirms no token is currently `CALLED` or `SERVING`, sorts waiting tokens (`is_priority=True` first, then lowest daily `number`), and performs a conditional `save_token(..., expected_status=WAITING)`.
3. On success, `WebSocketBroadcaster` immediately pushes `"token_called"` to visitor/staff/board tabs.
4. Asynchronously, `TokensTable`'s DynamoDB Stream invokes `NotifierFunction`, which atomically flips `notifiedCalled` / `notifiedNear` via conditional `update_item` and sends plain text + HTML emails via Amazon SES.

## 3. Data Model Summary (No Full-Table Scans)
| Table | Keys | GSIs | Retention / Protection |
| --- | --- | --- | --- |
| `QueuesTable` (`waitless-queues-*`) | `queueId` (PK) | `owner-index` (`ownerId`, `createdAt`), `status-index` (`status`, `queueId`) | Retained + **PITR enabled** |
| `TokensTable` (`waitless-tokens-*`) | `queueDay = "{queueId}#{YYYY-MM-DD}"` (PK), `number` (SK) | `tokenId-index` (`tokenId`) | **30-day TTL** + DynamoDB Stream |
| `CountersTable` (`waitless-counters-*`) | `counterKey` (PK) | — | **TTL enabled** |
| `ConnectionsTable` (`waitless-connections-*`) | `connectionId` (PK) | `queue-index` (`queueId`) | **2-hour TTL** |

See [data-model.md](data-model.md) for attribute layouts and [realtime.md](realtime.md) for WebSocket sequence diagrams.

## 4. Automation & Polling Fallback
- **No-Show Sweeper (`SweeperFunction`):** Triggered every 1 minute by EventBridge Scheduler; queries `QueuesTable` via `status-index` for `OPEN` queues only, skips any `CALLED` token past `grace_minutes` using conditional writes, and broadcasts `"token_auto_skipped"`.
- **Polling Safety Net:** Frontend hooks (`useTokenStatus`, `useStaffQueue`, `useBoardStatus`) maintain WebSockets when `VITE_WS_URL` is active with 60s safety polls, and automatically fall back to 4–5s visibility-aware polling whenever WebSockets drop or are unconfigured.
