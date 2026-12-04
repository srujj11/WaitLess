# Real-Time WebSocket Fan-Out Benchmark

> **Status (`ADR 004 — Option A`):** `[PENDING AWS DEPLOYMENT]` — Live AWS WebSocket fan-out latency numbers have **not** been measured yet because no AWS account/stack is currently deployed. No simulated or estimated cloud latency numbers are recorded here.

## What this benchmark measures
`scripts/realtime_load_test.py` connects N simultaneous WebSocket clients to one `queueId`, triggers a real state change via the HTTP API (`join_queue` + `cancel`), and records how many milliseconds elapse until every connected listener receives `{"type": "queue_updated", "queueId": ..., "reason": ...}`:

- **Min:** fastest client delivery time
- **Median (p50):** typical delivery time (half faster, half slower)
- **p95:** 95th percentile delivery time (95% of visitors receive updates at or below this latency — prevents outliers from hiding behind averages)
- **Max:** slowest single client in the fan-out batch

## How to run once AWS stack is deployed
```bash
pip install websockets
python scripts/realtime_load_test.py \
  --ws-url wss://<api-id>.execute-api.ap-south-1.amazonaws.com/dev \
  --api-url https://<http-api-id>.execute-api.ap-south-1.amazonaws.com/dev \
  --queue-id demo-clinic \
  --clients 100 \
  --rounds 3
```

## Recorded Results (100 listeners on same queue)

| Environment | Clients | Min (ms) | Median p50 (ms) | p95 (ms) | Max (ms) | Status |
| --- | ---: | --- | --- | --- | --- | --- |
| AWS `ap-south-1` (`dev`) | 100 | `[PENDING AWS DEPLOYMENT]` | `[PENDING AWS DEPLOYMENT]` | `[PENDING AWS DEPLOYMENT]` | `[PENDING AWS DEPLOYMENT]` | Awaits `sam deploy` |
