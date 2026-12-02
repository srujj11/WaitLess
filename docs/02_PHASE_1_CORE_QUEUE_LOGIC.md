# Phase 1 â€” Core Queue Logic (the "brain")

**Goal:** All queue rules working as plain Python with tests â€” no cloud, no database, no web. If this phase is solid, everything else is just plumbing.
**You (the Owner) will learn:** state machines, clean architecture, the repository pattern, unit testing, time handling.
**Needs AWS?** No.
**Explanation file to maintain:** `docs/learn/phase-01-core-queue-logic.md`

> Rule for this whole phase: **nothing in `domain/` may import `boto3`, HTTP libraries, or anything cloud-related.** Pure Python only.

---

## Concepts (explain these in the notes using bakery/clinic comparisons)
- **Token** = the paper slip with a number. **Queue** = one counter/doctor with its own line.
- **Token life cycle (state machine):**
```
WAITING â”€â”€callâ”€â”€â–¶ CALLED â”€â”€startâ”€â”€â–¶ SERVING â”€â”€completeâ”€â”€â–¶ COMPLETED
   â”‚                â”‚  â–²
   â”‚                â”‚  â””â”€â”€â”€â”€ recall â”€â”€â”€â”€ SKIPPED
   â”‚                â””â”€â”€skip (no-show)â”€â”€â–¶ SKIPPED
   â””â”€â”€cancelâ”€â”€â–¶ CANCELLED      (CALLED can also be CANCELLED)
```
- **Queue status:** `OPEN`, `PAUSED` (no new joins, existing continue), `CLOSED` (no new joins; day finished).
- **Queue day:** token numbers restart at 1 every day, based on the queue's own timezone (default `Asia/Kolkata`).

---

## Part 1.1 â€” Models and constants

**Build:** in `backend/src/WaitLess/domain/`:
- `models.py`: `Queue` and `Token` dataclasses, `TokenStatus` and `QueueStatus` enums.
  - `Queue`: `queue_id`, `owner_id`, `name`, `org_name`, `prefix` (e.g. `"A"`), `status`, `timezone`, `default_service_minutes` (default 5), `max_waiting` (default 100), `grace_minutes` (default 5, used in Phase 7), `created_at`.
  - `Token`: `token_id` (unguessable random id), `queue_id`, `queue_date` (`YYYY-MM-DD`), `number`, `display_code` (e.g. `A-012`), `visitor_name`, `visitor_email` (optional), `is_priority`, `status`, timestamps: `created_at`, `called_at`, `started_at`, `completed_at`.
- `errors.py`: clear custom errors (`QueueClosedError`, `QueueFullError`, `InvalidTransitionError`, `NotFoundError`, `ValidationError`).
- `display_code(prefix, number)` helper.

**Done when:** models import cleanly, display code tests pass (`A`,`7` â†’ `A-007`).
**Commit:** `feat(domain): add queue and token models with status enums`

## Part 1.2 â€” Storage interface and in-memory repository

**Build:**
- `repositories/base.py`: an abstract `QueueRepository` (the "contract") with methods such as `save_queue`, `get_queue`, `list_queues_by_owner`, `next_token_number(queue_id, queue_date)` (atomic increment), `save_token`, `get_token`, `list_tokens(queue_id, queue_date)`.
- `repositories/memory.py`: `InMemoryRepository` implementing the contract using dictionaries.
- Shared test suite `tests/repository_contract.py` that any repository must pass (so DynamoDB can reuse it in Phase 2).

**Done when:** contract tests pass for the in-memory repo.
**Commit:** `feat(repo): add repository interface and in-memory implementation`

## Part 1.3 â€” Clock and queue day (time done right)

**Build:**
- `common/clock.py`: a `Clock` class (`now()` returns timezone-aware UTC) and a `FakeClock` for tests. Explain why we inject the clock instead of calling `datetime.now()` everywhere.
- `domain/queue_day.py`: `queue_date_for(now, timezone)` returns the local `YYYY-MM-DD` using `zoneinfo`.
- Tests around midnight in Asia/Kolkata (e.g. 18:31 UTC is already the next day in India).

**Done when:** tests prove the date flips at local midnight, not UTC midnight.
**Commit:** `feat(domain): add injectable clock and timezone-aware queue day`

## Part 1.4 â€” Join the queue

**Build:** `domain/service.py` with a `QueueService(repo, clock)` class. First method: `join_queue(queue_id, visitor_name, visitor_email=None, is_priority=False)`.
- Validate name (1â€“60 chars, trimmed) and email (simple format check, optional).
- Refuse when queue is `PAUSED`/`CLOSED` or when waiting count â‰¥ `max_waiting`.
- Get the next number from the repo (atomic), build the display code, create a `WAITING` token.
- Return the token plus its position.

**Done when:** tests cover happy path, numbering 1,2,3, restart at 1 on a new day, paused/closed/full errors, bad input.
**Commit:** `feat(domain): implement join queue with validation and daily numbering`

## Part 1.5 â€” Staff actions and the state machine

**Build:** in `QueueService`: `call_next`, `start_serving`, `complete`, `skip`, `recall`, `cancel`.
- Central table of **allowed transitions**; anything else raises `InvalidTransitionError` with a friendly message.
- `call_next` picks the correct waiting token (see priority rule in 1.6) and returns `None`/clear message when nobody is waiting.
- Set the right timestamps on each transition.
- Rule: one queue can have only **one** token in `CALLED` or `SERVING` at a time (the counter serves one person). Decide and document in an ADR if you choose differently.

**Done when:** table-driven tests cover every valid and invalid transition.
**Commit:** `feat(domain): add token state machine and staff actions`

## Part 1.6 â€” Priority tokens and fair ordering

**Build:**
- Waiting order: **priority first, then lowest number** (so priority people jump ahead of normal ones but never ahead of someone already CALLED/SERVING).
- Guard against abuse: a queue setting `priority_ratio` is NOT required; instead keep it simple and mention in the notes how real systems verify priority at the counter.
- Add `get_position(token)` = number of WAITING tokens ahead + 1 (returns `0` if token is CALLED/SERVING).

**Done when:** tests prove ordering: e.g. numbers 1,2,3 waiting, number 4 priority â†’ order is 4,1,2,3.
**Commit:** `feat(domain): add priority ordering and position calculation`

## Part 1.7 â€” Wait time estimate (ETA)

**Build:** `domain/eta.py`:
- `average_service_minutes(queue, today_completed_tokens)`: average of the last 10 completed tokens' service time (`completed_at - started_at`); fall back to `queue.default_service_minutes` when there is no data.
- `estimate_wait_minutes(position, average)` = people ahead Ã— average, rounded up; handle position 0.
- Include these in the token status result returned to callers.

**Done when:** tests for no data, little data, many data, outliers (a 90-minute service shouldn't ruin the average â€” use a cap or median, and explain your choice in an ADR).
**Commit:** `feat(domain): add rolling average wait time estimate`

## Part 1.8 â€” Queue-level views and stats

**Build:** service methods that the API will need later:
- `get_queue_status(queue_id)` â†’ name, status, now serving (display code), waiting count, average wait.
- `get_token_status(token_id)` â†’ token info, position, ETA, "is it my turn?" flag.
- `list_today_tokens(queue_id)` (for staff), `get_today_summary(queue_id)` (served, waiting, skipped, cancelled).
- `create_queue`, `set_queue_status` (open/pause/close) with owner checks (`owner_id` must match).

**Done when:** tests pass; coverage of `domain/` is above 90% (run `pytest --cov` if you add `pytest-cov`).
**Commit:** `feat(domain): add queue status views, summary and queue management`

## Part 1.9 â€” Tiny demo + explanation

**Build:**
- `backend/scripts/demo_cli.py`: a text demo â€” create a queue, join 5 people, call next, complete, print positions/ETAs. (This is the thing the Owner can run and show a friend.)
- Complete `docs/learn/phase-01-core-queue-logic.md`.

**Commits:** `docs(backend): add domain demo script` â†’ `docs: add phase 1 explained notes`

---

## Phase 1 wrap-up
Tag `phase-1-complete`. In the Phase Report, show the demo output and the transition diagram.

## Seed interview questions
1. What is a state machine? Why did we model a token as one?
2. Why keep business rules separate from the database and web code?
3. What is the repository pattern? What do we gain from it?
4. Why do we pass a clock into the service instead of calling `datetime.now()`?
5. Explain how the wait-time estimate works. What are its weaknesses? How would you improve it?
6. How do priority tokens work, and how could someone abuse them?
7. Why do token numbers restart every day, and how do we decide "today" for a clinic in India?
8. What happens if two staff members click "Call next" at the same moment? (We'll fix it for real in Phase 2 â€” what do you expect?)
9. What is a unit test? What is the difference from an integration test?
10. What is a dataclass and an enum in Python, and why did we use them?
11. How do you test code that depends on the current time?
12. If the queue is empty and staff press "Call next", what should happen and why?
