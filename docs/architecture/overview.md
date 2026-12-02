# WaitLess — Architecture Overview

WaitLess is a serverless Virtual Queue & Token System designed around three clients:
- **Visitor phone app** (no login): join a queue via QR/link, watch live token position and ETA, cancel, and receive alerts.
- **Staff dashboard** (Cognito login): manage queues, call next, start, complete, skip, recall, print QR posters, and inspect analytics.
- **Waiting-room TV display board** (public, read-only): displays "Now serving" and upcoming token codes without personal names.

## Target Cloud Architecture

```mermaid
flowchart LR
  Visitor[Visitor phone] --> CF[CloudFront + S3<br/>React app]
  Staff[Staff dashboard] --> CF
  Board[TV display board] --> CF
  Visitor -->|HTTPS| API[API Gateway<br/>HTTP API]
  Staff -->|HTTPS + JWT| API
  Visitor -.->|WebSocket| WS[API Gateway<br/>WebSocket]
  Cognito[Cognito<br/>staff login] -.->|verifies JWT| API
  API --> L1[Lambda: REST handlers]
  WS --> L2[Lambda: realtime]
  L1 --> DB[(DynamoDB)]
  L2 --> DB
  L1 -->|after each change| L2
  DB -->|Streams| L3[Lambda: notifier] --> SES[SES email]
  EB[EventBridge schedule] --> L4[Lambda: no-show sweeper] --> DB
  L1 & L2 & L3 & L4 --> CW[CloudWatch logs + alarms]
```

## Local-First Development (Phases 0–4)
Before deploying to AWS in Phase 5, the pure-Python `domain/` layer runs with an `InMemoryRepository` and a standard-library local dev server, while the DynamoDB repository is tested locally using `moto`.
