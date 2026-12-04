# Architectural Decision Records (ADR) Index

All key design choices in WaitLess are recorded below with alternatives considered and honest trade-offs.

| # | Decision | One-Line Summary | Link |
| --- | --- | --- | --- |
| **001** | **Tech Stack** | React + Vite frontend, pure Python 3.12 Lambda backend, AWS SAM IaC, and DynamoDB in `ap-south-1`. | [001-tech-stack.md](001-tech-stack.md) |
| **002** | **ETA Formula** | Estimate wait time using rolling median of the last 10 completed tokens so rare long appointments don't skew ETAs. | [002-eta-median.md](002-eta-median.md) |
| **003** | **DynamoDB Design** | Model queues, daily token partitions (`queueDay`), atomic counters, and GSIs for zero full-table Scans. | [003-dynamodb-design.md](003-dynamodb-design.md) |
| **004** | **Local-First & Zero-Spend Option A** | Build complete deploy-ready SAM/IaC + `moto` tests locally while deferring live AWS account creation and never faking cloud runs. | [004-local-first-no-aws-deferral.md](004-local-first-no-aws-deferral.md) |
| **005** | **WebSocket vs. Polling vs. SSE** | Choose API Gateway WebSocket + DynamoDB connection registry with adaptive HTTP polling fallback for serverless instant push. | [005-websocket-vs-polling-vs-sse.md](005-websocket-vs-polling-vs-sse.md) |
| **006** | **Notification Channels** | Use in-browser alerts + optional SES email rather than Indian SMS gateways that require TRAI DLT compliance. | [006-notification-channels.md](006-notification-channels.md) |
| **007** | **Custom JSON Logger** | Keep a zero-dependency stdlib JSON logger enforcing PII stripping instead of adding `aws-lambda-powertools`. | [007-structured-logging-custom-vs-powertools.md](007-structured-logging-custom-vs-powertools.md) |
