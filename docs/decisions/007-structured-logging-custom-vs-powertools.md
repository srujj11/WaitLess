# ADR 007: Custom Stdlib JSON Logger vs. AWS Lambda Powertools

- **Status:** Accepted
- **Date:** 2026-12-04

## Context
Every WaitLess Lambda (`PublicApi`, `StaffApi`, `Realtime`, `Notifier`, `Sweeper`) should emit structured JSON logs (`request_id`, `route`, `status`, `duration_ms`, `queue_id`) with zero personal data so CloudWatch Logs Insights queries work out of the box.

## Decision
Keep our lightweight custom JSON logger built solely on Python's stdlib `logging` + `json` (`waitless.common.logging`) instead of adding `aws-lambda-powertools` as a runtime dependency.

## Consequences
- **Pros:** Zero external Lambda dependencies/layers (faster cold starts, simpler SAM packaging), strict built-in PII key stripping (`visitorName`, `visitorEmail`, `email`, `Authorization`), and clean unit testing with `caplog`.
- **Cons:** Lacks Powertools extras (X-Ray SDK auto-patching, batch-failure utility helpers) — easily swapped later in `common/logging.py` without touching domain or handler business logic.
