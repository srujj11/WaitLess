# Phase 8 — Analytics Dashboard (Explained Simply)

> **Demo & Cloud Status (ADR 004):** Analytics calculations, the `GET /queues/{queueId}/analytics` API + SAM route, demo history seeding, Recharts visualizations, and PII-free CSV export run locally and in unit/moto tests. Any numbers shown in local screenshots or demos come from generated synthetic **DEMO DATA** (`scripts/seed_history.py`) rather than live clinic traffic.

## The one-line summary
Clinic managers get clear answers to "how long do people actually wait?", "when is our rush hour?", and "how many visitors never show up?" without touching Excel or leaking visitor emails.

## Part 8.1 — Analytics calculations (pure Python)
### What we built (in simple words)
A standalone Python module (`domain/analytics.py`) with zero AWS dependencies that computes daily volume, outcomes (`served`, `skipped`, `cancelled`, `noShowRate`), average/median/90th-percentile (`p90`) wait and service times, and local-timezone hourly arrivals.

### How it works, step by step
1. **Wait time** is `called_at - created_at` (how long the visitor waited before being called). **Service time** is `completed_at - started_at`. Incomplete/waiting tokens are skipped cleanly without crashing or pulling down averages with `0`.
2. **Median & p90:** Instead of relying only on the mean (which one 90-minute complicated appointment can skew), we compute `median` (typical visitor) and `p90` (90% of visitors wait at or below this time).
3. **Peak hours:** Timestamps are converted from UTC into `queue.timezone` (`ZoneInfo`) before grouping into hours `0..23`.

### Where to find it in the code
- `backend/src/waitless/domain/analytics.py`
- `backend/tests/test_analytics.py`
