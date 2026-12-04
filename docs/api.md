# WaitLess API Reference

Base URL (local dev server): `http://localhost:8000` (start with `npm run dev:backend`, which seeds `demo-clinic` for staff user `dev-staff-1`).

## Authentication
- **Public endpoints:** No auth required.
- **Staff endpoints:**
  - Production (`AUTH_MODE=cognito`): `Authorization: Bearer <Cognito-JWT>`
  - Local dev (`AUTH_MODE=dev`): `X-Dev-User: <staff-id>` (e.g. `dev-staff-1`)

## Error Format & Status Codes
All errors return JSON:
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Visitor name must be between 1 and 60 characters"
  }
}
```
| Status | Code(s) | Meaning |
|---|---|---|
| `400` | `VALIDATION_ERROR` | Bad JSON, missing/invalid fields, invalid timezone or status |
| `401` | `UNAUTHORIZED` | Missing/invalid auth header or JWT |
| `403` | `FORBIDDEN` | Authenticated user does not own the queue |
| `404` | `NOT_FOUND` | Unknown queue, token, or route |
| `409` | `CONFLICT`, `INVALID_TRANSITION`, `QUEUE_CLOSED` | Concurrent state change, illegal transition, or queue paused/closed |
| `429` | `QUEUE_FULL` | Queue reached `maxWaiting` |
| `500` | `INTERNAL_ERROR` | Unexpected server error (no internals exposed) |

---

## Public Endpoints (Visitor & Display Board)

### `GET /queues/{queueId}`
Returns public queue info (never exposes visitor names or emails).
```bash
curl http://localhost:8000/queues/demo-clinic
```
Response (`200`):
```json
{
  "queueId": "demo-clinic",
  "name": "Dr. Rao",
  "orgName": "City Clinic",
  "prefix": "A",
  "status": "OPEN",
  "nowServing": null,
  "nowServingStatus": null,
  "nextUp": ["A-003", "A-001", "A-002"],
  "waitingCount": 3,
  "averageServiceMinutes": 5.0,
  "estimatedWaitMinutes": 15
}
```

### `POST /queues/{queueId}/tokens`
Join the queue. Supports optional `Idempotency-Key` header (`201` on creation, `200` on replay).
```bash
curl -X POST http://localhost:8000/queues/demo-clinic/tokens \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: join-123" \
  -d '{"visitorName":"Esha","visitorEmail":"esha@example.com","isPriority":false}'
```
Response (`201`):
```json
{
  "tokenId": "tok_...",
  "queueId": "demo-clinic",
  "queueDate": "2026-12-02",
  "number": 4,
  "displayCode": "A-004",
  "visitorName": "Esha",
  "isPriority": false,
  "status": "WAITING",
  "createdAt": "2026-12-02T06:00:00+00:00",
  "calledAt": null,
  "startedAt": null,
  "completedAt": null,
  "queueName": "Dr. Rao",
  "orgName": "City Clinic",
  "queueStatus": "OPEN",
  "position": 4,
  "estimatedWaitMinutes": 15,
  "isYourTurn": false
}
```

### `GET /tokens/{tokenId}`
Check live status, position, and ETA for one token (omits `visitorEmail`).
```bash
curl http://localhost:8000/tokens/<tokenId>
```

### `POST /tokens/{tokenId}/cancel`
Visitor cancels a `WAITING` or `CALLED` token.
```bash
curl -X POST http://localhost:8000/tokens/<tokenId>/cancel
```

---

## Staff Endpoints (Auth Required)

### `POST /queues`
Create a new queue (`201`).
```bash
curl -X POST http://localhost:8000/queues \
  -H "Content-Type: application/json" \
  -H "X-Dev-User: dev-staff-1" \
  -d '{"name":"Lab Counter","orgName":"City Clinic","prefix":"L","defaultServiceMinutes":4}'
```

### `GET /my/queues`
List all queues owned by the current staff user (`200`).
```bash
curl http://localhost:8000/my/queues -H "X-Dev-User: dev-staff-1"
```

### `PATCH /queues/{queueId}`
Update queue settings or status (`OPEN`, `PAUSED`, `CLOSED`) (`200`).
```bash
curl -X PATCH http://localhost:8000/queues/demo-clinic \
  -H "Content-Type: application/json" \
  -H "X-Dev-User: dev-staff-1" \
  -d '{"status":"PAUSED"}'
```

### `GET /queues/{queueId}/tokens`
List today's tokens and `waitingOrder` IDs for the queue owner (`200`).
```bash
curl http://localhost:8000/queues/demo-clinic/tokens -H "X-Dev-User: dev-staff-1"
```

### `GET /queues/{queueId}/summary`
Get today's counts (`served`, `waiting`, `called`, `serving`, `skipped`, `cancelled`, `total`, `averageServiceMinutes`) (`200`).
```bash
curl http://localhost:8000/queues/demo-clinic/summary -H "X-Dev-User: dev-staff-1"
```

### `POST /queues/{queueId}/call-next`
Call the next waiting token (`200` with `{"token": ...}` or `{"token": null}` if empty).
```bash
curl -X POST http://localhost:8000/queues/demo-clinic/call-next -H "X-Dev-User: dev-staff-1"
```

### `POST /tokens/{tokenId}/start`
Move a `CALLED` token to `SERVING` (`200`).
```bash
curl -X POST http://localhost:8000/tokens/<tokenId>/start -H "X-Dev-User: dev-staff-1"
```

### `POST /tokens/{tokenId}/complete`
Move a `SERVING` token to `COMPLETED` (`200`).
```bash
curl -X POST http://localhost:8000/tokens/<tokenId>/complete -H "X-Dev-User: dev-staff-1"
```

### `POST /tokens/{tokenId}/skip`
Mark a `CALLED` token as `SKIPPED` (`200`).
```bash
curl -X POST http://localhost:8000/tokens/<tokenId>/skip -H "X-Dev-User: dev-staff-1"
```

### `POST /tokens/{tokenId}/recall`
Call a `SKIPPED` token again (`200`).
```bash
curl -X POST http://localhost:8000/tokens/<tokenId>/recall -H "X-Dev-User: dev-staff-1"
```


### `GET /queues/{queueId}/analytics?days=7`
Aggregate daily stats (`served`, `skipped`, `cancelled`, `noShowRate`, wait/service `avgMinutes`/`medianMinutes`/`p90Minutes`), timezone-aware hourly volume (`hourly`, `peakHours`), and PII-free token timings for `1..14` days (`200`).
```bash
curl "http://localhost:8000/queues/demo-clinic/analytics?days=7" -H "X-Dev-User: dev-staff-1"
```
