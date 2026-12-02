# WaitLess — DynamoDB Data Model & Access Patterns

WaitLess uses three on-demand DynamoDB tables designed so every hot path uses a direct `GetItem`, `UpdateItem`, or `Query` — **never a full-table `Scan`**.

## Tables

### 1. `waitless-queues`
Stores queue metadata and configuration.
- **Primary Key:** `queueId` (String, Partition Key)
- **GSI `owner-index`:**
  - Partition Key: `ownerId` (String)
  - Sort Key: `createdAt` (String, ISO-8601 UTC)
- **Attributes:** `queueId`, `ownerId`, `name`, `orgName`, `prefix`, `status` (`OPEN` | `PAUSED` | `CLOSED`), `timezone`, `defaultServiceMinutes` (Number), `maxWaiting` (Number), `graceMinutes` (Number), `createdAt` (String).

### 2. `waitless-tokens`
Stores visitor tokens partitioned by queue and local calendar day.
- **Primary Key:**
  - Partition Key: `queueDay` (String) = `"{queueId}#{YYYY-MM-DD}"`
  - Sort Key: `number` (Number) — 1, 2, 3...
- **GSI `tokenId-index`:**
  - Partition Key: `tokenId` (String)
- **TTL Attribute:** `ttl` (Number, Unix epoch seconds = `createdAt + 30 days`) for automatic cleanup of old tokens.
- **Attributes:** `queueDay`, `number`, `tokenId`, `queueId`, `queueDate`, `displayCode`, `visitorName`, `visitorEmail` (optional), `isPriority` (Boolean), `status`, `createdAt`, `calledAt`, `startedAt`, `completedAt`, `ttl`.

> **Why `queueDay = "{queueId}#{YYYY-MM-DD}"`?**
> Each new calendar day automatically starts a fresh DynamoDB partition, so daily token lists stay small, ordered by `number`, and restart at `1` naturally without deleting yesterday's history.

### 3. `waitless-counters`
Stores atomic daily token counters and short-lived idempotency keys.
- **Primary Key:** `counterKey` (String, Partition Key)
  - Daily counter item: `"{queueId}#{YYYY-MM-DD}"` with attribute `lastNumber` (Number), incremented atomically via `UpdateItem ... ADD lastNumber :one` (`ReturnValues="UPDATED_NEW"`).
  - Idempotency item: `"IDEM#{queueId}#{idempotencyKey}"` with `tokenId` (String) and `ttl` (epoch seconds = `now + 24 hours`), written with `attribute_not_exists(counterKey)` so retries return the existing token.

---

## Access Patterns Table

Every Phase 1 service method and Phase 2 endpoint maps to an O(1) or partition-scoped operation:

| Operation / Endpoint | Table or Index | DynamoDB Operation | Key / Condition |
|---|---|---|---|
| `create_queue` / `update_queue` / `set_queue_status` | `waitless-queues` | `PutItem` | `queueId` |
| `get_queue` (`GET /queues/{queueId}`) | `waitless-queues` | `GetItem` | `Key = {queueId}` |
| `list_queues_by_owner` (`GET /my/queues`) | `waitless-queues` (`owner-index`) | `Query` | `ownerId = :ownerId` |
| `next_token_number` (`POST /queues/{id}/tokens`) | `waitless-counters` | `UpdateItem` | `counterKey = "{queueId}#{date}"`, `ADD lastNumber :one` |
| Idempotent join check/store | `waitless-counters` | `GetItem` / `PutItem` | `counterKey = "IDEM#{queueId}#{key}"`, `attribute_not_exists` |
| `save_token` (create) | `waitless-tokens` | `PutItem` | `queueDay`, `number` |
| `save_token` (transition) | `waitless-tokens` | `PutItem` | `ConditionExpression: #status = :expected` |
| `get_token` (`GET /tokens/{tokenId}` & actions) | `waitless-tokens` (`tokenId-index`) | `Query` (Limit=1) | `tokenId = :tokenId` |
| `list_tokens` (queue status, call-next, summary) | `waitless-tokens` | `Query` | `queueDay = "{queueId}#{date}"` (ordered by `number`) |
