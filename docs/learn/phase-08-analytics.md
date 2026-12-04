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


## Part 8.2 — Analytics API
### What we built (in simple words)
We added `GET /queues/{queueId}/analytics?days=7` (1 to 14 days, staff owner only) returning daily outcomes, wait/service averages and percentiles, hourly arrivals, and PII-free token timings.

### How it avoids table Scans (simply)
Instead of scanning all tokens across every clinic, `QueueService.get_queue_analytics` runs one fast DynamoDB **Query per day** (`queueId#YYYY-MM-DD`, at most 14 queries) and adds a lightweight 30-second in-Lambda TTL cache when running against DynamoDB (`STORAGE_BACKEND=dynamodb`).

### Where to find it in the code
- `backend/src/waitless/domain/service.py` — `get_queue_analytics`
- `backend/src/waitless/common/serializers.py` — `serialize_analytics` (strips `visitorName` & `visitorEmail`)
- `backend/src/waitless/handlers/staff.py` — route validation, 30s memo cache
- `infra/template.yaml`, `docs/api.md`, & `backend/tests/test_analytics_api.py`


## Part 8.3 — Demo history generator
### What we built (in simple words)
`scripts/seed_history.py` creates deterministic synthetic history (morning rush around 9–11 AM, lunch dip around 1 PM, variable wait/service durations, and realistic skip/cancel rates) clearly tagged with **`[DEMO DATA]`** so nobody confuses synthetic numbers for real hospital patients.

### Honest portfolio rule
All demo dashboard figures come from generated synthetic data (`seed_history.py`) and must be labeled **Demo Data / Synthetic** whenever shown in screenshots, interviews, or resumes.

### Where to find it in the code
- `scripts/seed_history.py` (works locally or against DynamoDB with `--cloud` + confirmation)
- `backend/dev_server.py` (`--seed-history` flag) & `backend/tests/test_seed_history.py`


## Part 8.4 — Analytics page
### What we built (in simple words)
Staff can open `/staff/queues/:queueId/analytics` (from either the Staff Dashboard or Control Panel) to inspect KPI cards (**Average wait**, **90th percentile wait (p90)**, **Average service time**, **No-show rate**), switch between **Today**, **3 days**, and **7 days**, and view three `recharts` visualizations—each paired with an expandable HTML table for screen-reader and keyboard accessibility.

### How to explain each chart in one sentence
- **Tokens per hour (Bar chart):** Shows how many visitors arrived each hour in the clinic's local timezone, with rush-hour peaks highlighted in teal so reception knows when to add counter staff.
- **Wait time trend (Line chart):** Tracks daily average wait alongside 90th-percentile (`p90`) wait in minutes, showing whether tail waits are improving over the week.
- **Daily token outcomes (Stacked bar chart):** Splits each day's tokens into **Served**, **Skipped** (no-show), and **Cancelled** so managers see lost appointments at a glance.

## Part 8.5 — CSV export (and why hourly ETA was kept as rolling median)
- **Download CSV:** Exports a clean CSV right in the browser with `Display Code`, `Date`, `Status`, `Priority`, timestamps, and wait/service minutes—explicitly excluding `visitorEmail` and `visitorName`.
- **ETA stretch note:** We kept Phase 1's rolling median over the last 10 completed visits rather than blending multi-day hour-of-day overrides, keeping wait estimates adaptive to today's actual doctor speed without extra cross-day query overhead.

## Interview Questions & Answers (Phase 8)

1. **What metrics matter for a queue system and why?**  
   Wait time (`called_at - created_at`, average & `p90`), service time (`completed_at - started_at`), no-show rate (`skipped / total`), and hourly arrivals (`peakHours`). Together they tell managers staffing needs, bottleneck length, and wasted counter slots.

2. **Average vs median vs 90th percentile — which is best for wait times and why?**  
   Average gets pulled upward by one rare outlier; **median (`p50`)** describes the typical visitor cleanly, while **`p90`** protects 9 out of 10 visitors by exposing tail waits when staffing lags. Showing both median/average and `p90` together gives the honest picture.

3. **How do you calculate "peak hour" correctly across timezones?**  
   Tokens store UTC timestamps (`created_at`), and `compute_hourly_distribution` converts each timestamp into the queue's `ZoneInfo(queue.timezone)` (for example `Asia/Kolkata`) before reading `.hour`. Otherwise, 10:00 AM IST would mis-bucket as 04:00 AM UTC.

4. **How does our analytics endpoint fetch several days of data efficiently?**  
   Because `TokensTable`'s partition key is `queueDay = "{queueId}#{YYYY-MM-DD}"`, `get_queue_analytics` issues one targeted DynamoDB **`Query` per day** (at most 14 queries for 14 days), sorted chronologically.

5. **Why not just Scan the table? What would go wrong at scale?**  
   A `Scan` reads every row across all queues and all history, costing O(total rows in entire database), hitting 1 MB page limits repeatedly, burning RCU budget, and throttling live visitor/staff writes.

6. **How would you precompute analytics for a large hospital with thousands of tokens a day?**  
   Hook a DynamoDB Stream consumer (like our `NotifierFunction` pattern) that increments daily and hourly aggregate summary items (`STATS#queueId#YYYY-MM-DD`) in real time as tokens transition, so reading 30 or 90 days of analytics becomes 1 small query instead of re-reading thousands of raw tokens.

7. **How do you handle missing or bad data (tokens never completed)?**  
   `token_wait_minutes` requires `called_at >= created_at`, and `token_service_minutes` requires `completed_at >= started_at`. Uncalled or still-waiting tokens are excluded from duration denominators (and return `0.0` safely on empty days instead of raising `ZeroDivisionError`).

8. **What is the no-show rate and how is it calculated here?**  
   `round((skipped / total) * 100, 1)` per day and across the selected range—the percentage of issued tokens that became `SKIPPED` (no-show when called).

9. **Why does the CSV export exclude emails?**  
   Exported spreadsheets regularly get shared on Slack/email or stored unencrypted on reception PCs. Excluding `visitorEmail` and `visitorName` follows WaitLess's data-minimization privacy policy (`docs/privacy.md`) while giving managers full operational timings.

10. **Why mark generated data as DEMO DATA? How do you describe it honestly on a resume?**  
    Synthetic records (`scripts/seed_history.py`) simulate clinic rush curves for UI testing and demos. Marking the queue `[DEMO DATA]` prevents mistaking mock spikes for live customer KPIs—and on a resume, metrics must describe real capabilities or explicitly note simulated datasets rather than fabricated production claims.

11. **How did you make charts accessible?**  
    Every Recharts figure includes a plain-text peak summary where applicable, explicit axis unit labels (`minutes` / `Tokens`), high-contrast distinct colors, and an expandable semantic HTML `<table className="ui-table">` beneath each chart for keyboard and screen-reader users.

12. **What caching did you consider, and what are the risks of stale analytics?**  
    `handlers/staff.py` caches DynamoDB analytics responses in memory for 30 seconds (`ANALYTICS_CACHE_TTL_SECONDS`). The trade-off is saving repeated multi-day queries on rapid clicks in exchange for seeing up to 30-second stale numbers right after a token is served—fine for historical charts, whereas live queue views remain uncached.

## 30-second interview pitch (Phase 8)
> "WaitLess turns raw token timestamps into actionable clinic analytics without touching a table Scan. `domain/analytics.py` computes timezone-aware peak hours, no-show rates, and p90 wait/service durations across partition-keyed `queueDay` queries (`1..14` days) with a 30-second in-Lambda TTL cache. On the frontend, managers inspect Recharts bar, line, and stacked outcome charts with accessible HTML table summaries and can export PII-free CSV reports—tested locally with a deterministic `[DEMO DATA]` generator."
