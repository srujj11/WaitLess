# WaitLess — Privacy & Data Retention

WaitLess is built around data minimization: collect only what is needed to run a virtual queue cleanly, hide personal details from public screens, and auto-expire temporary records.

## 1. What personal data we store
| Data | Where stored | Purpose | Visibility |
| --- | --- | --- | --- |
| **Visitor display name** | `waitless-tokens` (`visitorName`) | Help reception call the right person | Queue owner/staff only (never shown on `/board/:queueId` or `/q/:queueId`) |
| **Visitor email** *(optional)* | `waitless-tokens` (`visitorEmail`) | Send optional "Almost your turn" and "It's your turn" SES notifications | Server-side only (used by `NotifierFunction`; never broadcast via WebSockets or public APIs) |
| **Staff email / identity** | Amazon Cognito (`StaffUserPool`) | Authenticate queue owners (`ownerId`) | Staff login session only |
| **WebSocket `connectionId`** | `waitless-connections` | Push tiny `{"type": "queue_updated"}` events to open browser tabs | Server-side only |

## 2. How long data is retained (TTL)
- **Tokens (`waitless-tokens`):** Automatically assigned a DynamoDB **`ttl` of 30 days** (`created_at + 2,592,000 seconds`).
- **Idempotency / daily counters (`waitless-counters`):** Automatically assigned a **`ttl`** so stale daily keys expire cleanly.
- **WebSocket connections (`waitless-connections`):** Automatically assigned a **`ttl` of 2 hours** (`7,200 seconds`) on `$connect` / `subscribe`.

> **Important DynamoDB TTL note:** DynamoDB TTL runs as an asynchronous background reaper and typically deletes expired items **within ~48 hours** of the `ttl` timestamp—deletion is **not** instant to the exact second. Application logic should never treat `ttl` alone as an access-control cutoff.

## 3. Who can see what
- **TV Display Board (`/board/:queueId`) & Public Queue Status (`GET /queues/{queueId}`):** Returns only queue metadata, counts, and anonymous display codes (e.g., `A-004`). Zero visitor names or emails.
- **Visitor Ticket (`/t/:tokenId`):** Protected by an unguessable cryptographic URL token (`tok_<random>`). Only shows the visitor's own token status and queue position.
- **Staff Views (`/staff/...`):** Protected by Cognito JWT (`Authorization: Bearer <id_token>`) and scoped strictly by `queue.ownerId == staffSub`.
- **WebSocket broadcasts:** Contain only `{type, queueId, reason}` — zero names, emails, or PII.
- **Emails (Amazon SES):** Plain text + simple HTML with zero tracking pixels or third-party beacons.

## 4. Cancellation & deletion
- Visitors can leave a queue anytime with one confirmation step (`POST /tokens/{tokenId}/cancel`), removing them from the active waiting line.
- Historical token rows expire automatically via the 30-day DynamoDB TTL, and `Queue` records can be purged on stack deletion or operator cleanup.
