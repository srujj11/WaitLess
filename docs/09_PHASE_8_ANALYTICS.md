# Phase 8 â€” Analytics Dashboard

**Goal:** Help clinic managers answer: "How long do people wait? When are we busiest? How many no-shows?" â€” with clean charts.
**You (the Owner) will learn:** aggregating data efficiently, DynamoDB query patterns across days, data visualisation, the difference between averages and percentiles, CSV export.
**Needs AWS?** Yes.
**Explanation file to maintain:** `docs/learn/phase-08-analytics.md`

---

## Part 8.1 â€” Analytics calculations (pure Python first)

**Build:** `domain/analytics.py` (no AWS imports) with functions and tests:
- Per day: total tokens, served, skipped (no-show), cancelled, no-show rate.
- **Wait time** = `called_at - created_at`; **service time** = `completed_at - started_at`. Compute average, **median** and **90th percentile (p90)** for each.
- **Hourly distribution**: tokens created per local hour (use the queue's timezone) â†’ "peak hours".
- Handle empty days, missing timestamps and one-token days without crashing.

**Done when:** tests with hand-calculated expected values.
**Commit:** `feat(domain): add analytics calculations for wait time, service time and peak hours`

## Part 8.2 â€” Analytics API

**Build:**
- `GET /queues/{queueId}/analytics?days=7` (staff, owner-only): runs one **Query per day** (partition per queue-day, up to 14 days max), computes analytics, returns daily series + hourly distribution + totals.
- Validate `days` (1â€“14), keep response small, add a short in-Lambda memo (e.g. cache for 30â€“60 seconds) only if it's simple â€” explain the trade-off.
- Tests with moto-backed data across several days.
- Update `docs/api.md` and deploy.

**Done when:** endpoint returns correct numbers for the seeded data and rejects other owners (403).
**Commits:** `feat(api): add queue analytics endpoint` â†’ `chore(infra): deploy analytics route`

## Part 8.3 â€” Demo history generator

**Build:** `scripts/seed_history.py`:
- Creates realistic **fake historical data** for a demo queue: busier mornings, lunch dip, random no-shows, varying service times, last 7 days.
- Mark the generated queue clearly as **DEMO DATA** (name suffix or flag) so nobody mistakes it for real usage. Mention in the notes that screenshots/demo numbers come from generated data and must be described honestly in interviews and on the resume.
- Works locally (in-memory/dev server) and against the cloud (with `--cloud` flag and confirmation prompt).

**Commit:** `feat(scripts): add demo history generator for analytics`

## Part 8.4 â€” Analytics page

**Build:** `/staff/queues/:queueId/analytics` using `recharts`:
- KPI cards: average wait, p90 wait, average service time, no-show rate (for the selected range).
- Charts: bar chart of tokens per hour (peak hours highlighted), line chart of average wait per day, simple stacked/segmented bar for served/skipped/cancelled per day.
- Range selector (today / 3 / 7 days), loading skeletons, empty state ("Not enough data yet").
- Every chart has a text summary or table alternative (accessibility) and clear axis labels with units (minutes).

**Done when:** page renders with seeded data; tests for data-to-chart mapping functions.
**Commits:** `feat(frontend): add analytics page with kpi cards` â†’ `feat(frontend): add hourly, daily wait and outcome charts`

## Part 8.5 â€” CSV export and smarter ETA (small extras)

**Build:**
- "Download CSV" for the selected range (generated in the browser; **no visitor emails** in the export, only token code, times, status).
- **Optional stretch:** improve the ETA from Phase 1 using hour-of-day averages when enough data exists; keep the old logic as the fallback; add tests; write an ADR describing the trade-off. Skip if time is short and note it in `PROGRESS.md`.

**Commits:** `feat(frontend): add csv export for analytics` â†’ *(optional)* `feat(domain): use hour-of-day averages for eta when data is sufficient`

## Part 8.6 â€” Explanation

**Build:** complete `docs/learn/phase-08-analytics.md` (include a chart screenshot).
**Commit:** `docs: add phase 8 explained notes`

---

## Phase 8 wrap-up
Tag `phase-8-complete`. Phase Report: how to read each chart in one sentence (the Owner should be able to explain it to a clinic manager).

## Seed interview questions
1. What metrics matter for a queue system and why?
2. Average vs median vs 90th percentile â€” which is best for wait times and why?
3. How do you calculate "peak hour" correctly across timezones?
4. How does our analytics endpoint fetch several days of data efficiently? (Query per day partition.)
5. Why not just Scan the table? What would go wrong at scale?
6. How would you precompute analytics for a large hospital with thousands of tokens a day?
7. How do you handle missing or bad data (tokens never completed)?
8. What is the no-show rate and how is it calculated here?
9. Why does the CSV export exclude emails?
10. Why mark generated data as DEMO DATA? How do you describe it honestly on a resume?
11. How did you make charts accessible?
12. What caching did you consider, and what are the risks of stale analytics?
