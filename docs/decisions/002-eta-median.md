# ADR 002: Rolling Median for Wait-Time Estimates (ETA)

## Context
WaitLess estimates how many minutes a visitor will wait based on recently completed service durations (`completed_at - started_at`). In real clinics and offices, one complex case can occasionally take 60–90 minutes while normal visits take 5 minutes.

## Options considered
1. **Raw rolling mean of the last 10 completed tokens**
   - Simple, but one 90-minute outlier turns a 5-minute clinic into a 13.5-minute average.
2. **Capped rolling mean (clamp each sample to a fixed max, e.g. 30 minutes)**
   - Reduces outlier impact, but still pulls the estimate upward and introduces an arbitrary cap constant.
3. **Rolling median of the last 10 completed tokens**
   - Uses Python's standard-library `statistics.median`.
   - Completely ignores 1–2 extreme outliers while adapting smoothly when normal service speed shifts.

## Decision
Use the **rolling median of the last 10 completed tokens**, falling back to `queue.default_service_minutes` when there are no completed samples yet.

## Trade-offs
- **Gained:** Stable, outlier-resistant wait estimates with zero magic cap constants.
- **Given up:** If *every* visit genuinely takes slightly longer in a bimodal queue (e.g. 50% 2-min quick checks and 50% 20-min consults), a median reflects the middle rather than total throughput; Phase 8 analytics still reports both median and p90 separately.
