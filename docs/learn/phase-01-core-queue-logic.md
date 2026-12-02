# Phase 1 — Core Queue Logic (Explained Simply)

## The one-line summary
Before touching any database or website, we build the "brain" of WaitLess in plain Python—how tokens are numbered, called, served, skipped, and timed.

## Part 1.1 — Models and constants
### What we built (in simple words)
Imagine a bakery counter with a paper ticket dispenser. Before the bakery opens, you design the two things every counter uses: the **counter sign** (`Queue`) and the **paper ticket** (`Token`), plus a list of polite error messages (`QueueClosedError`, `QueueFullError`, etc.) for when something cannot happen.

### How it works, step by step
1. `QueueStatus` limits a queue to three clear modes: `OPEN`, `PAUSED`, or `CLOSED`.
2. `TokenStatus` limits a token to six stages: `WAITING`, `CALLED`, `SERVING`, `COMPLETED`, `SKIPPED`, or `CANCELLED`.
3. `Queue` and `Token` dataclasses group all fields cleanly in one place with safe defaults (`Asia/Kolkata`, `default_service_minutes=5`, `max_waiting=100`).
4. `display_code("A", 7)` turns prefix + number into a human-friendly ticket like `A-007`.

### Words you should know
- **Dataclass** — a Python shortcut (`@dataclass`) for creating classes that mainly hold data without writing boilerplate `__init__` code.
- **Enum (`StrEnum`)** — a fixed list of allowed text choices so nobody can accidentally write a typo like `"WAITTING"`.
- **Domain layer (`domain/`)** — the pure business rules of the app; it never imports AWS or web frameworks.

### Where to find it in the code
- `backend/src/waitless/domain/models.py` — `Queue`, `Token`, status enums, and `display_code()`.
- `backend/src/waitless/domain/errors.py` — custom domain errors (`ValidationError`, `NotFoundError`, `QueueClosedError`, etc.).
- `backend/tests/test_models.py` — tests for `display_code`, defaults, and error classes.

## Part 1.2 — Storage interface and in-memory repository
### What we built (in simple words)
Think of a power plug and a wall socket: any appliance with the same plug works in any matching socket. We created `QueueRepository` (the socket shape—what storage actions our app needs) and `InMemoryRepository` (a fast plug-in using Python dictionaries so everything runs without a cloud database). We also wrote a shared checklist of tests (`RepositoryContractTests`) that both the in-memory store and Phase 2's DynamoDB store must pass.

### How it works, step by step
1. `QueueRepository` defines abstract methods: saving/reading queues, atomically incrementing daily token numbers, and saving/listing tokens.
2. `InMemoryRepository` stores defensive copies (`replace(...)`) behind a thread lock so two callers cannot get the same token number or overwrite a stale token status.
3. `save_token(..., expected_status=...)` raises `ConflictError` if another staff member already changed that token.

### Words you should know
- **Repository pattern** — putting all save/load code behind one interface so the business logic doesn't care whether data lives in RAM or DynamoDB.
- **Atomic counter** — increasing a number in one unbreakable step so two people joining at the same millisecond never get the same token number.

### Where to find it in the code
- `backend/src/waitless/repositories/base.py` — `QueueRepository` abstract contract.
- `backend/src/waitless/repositories/memory.py` — `InMemoryRepository` implementation.
- `backend/tests/repository_contract.py` & `backend/tests/test_memory_repository.py` — shared contract tests.

## Part 1.3 — Clock and queue day (time done right)
### What we built (in simple words)
A clinic in India starts a fresh token roll at midnight Indian time (`Asia/Kolkata`), not midnight in London (UTC). And if our code called the computer's real clock directly everywhere, testing "what happens at midnight?" would mean staying up until midnight! So we built a `Clock` plug: real code uses the real UTC clock, while tests plug in a `FakeClock` that we can jump to any minute we want.

### How it works, step by step
1. `Clock.now()` always returns a timezone-aware UTC time.
2. `FakeClock` lets tests jump to `18:29 UTC` (which is `23:59` in India) and then advance 2 minutes to `18:31 UTC` (`00:01` the next day in India).
3. `queue_date_for(now, timezone_name)` converts that UTC instant into the queue's local `YYYY-MM-DD` date using Python's `zoneinfo` (plus `tzdata` on Windows).

### Words you should know
- **Dependency injection** — passing a helper like `clock` into a class instead of creating it inside, so tests can swap in a fake version easily.
- **Timezone-aware datetime** — a timestamp that knows which timezone it belongs to (UTC vs IST), preventing silent off-by-5.5-hour bugs.

### Where to find it in the code
- `backend/src/waitless/common/clock.py` — `Clock` and `FakeClock`.
- `backend/src/waitless/domain/queue_day.py` — `queue_date_for()` and `validate_timezone()`.
- `backend/tests/test_clock_and_queue_day.py` — midnight boundary tests for `Asia/Kolkata`.

## Part 1.4 — Join the queue
### What we built (in simple words)
This is what happens when a visitor walks up (or scans a QR code) and asks for a ticket. `QueueService.join_queue()` checks that the visitor's name is valid, makes sure the clinic isn't paused, closed, or full, grabs the next daily ticket number from the dispenser, and hands back a brand-new `WAITING` token like `A-001`.

### How it works, step by step
1. Trim and validate `visitor_name` (1–60 characters) and optional `visitor_email`.
2. Load the queue and verify its status is `OPEN` (not `PAUSED` or `CLOSED`).
3. Compute today's local date via `queue_date_for(now, queue.timezone)` and check that waiting tokens haven't reached `max_waiting`.
4. Request the next atomic number from `repo.next_token_number(queue_id, today)`—which automatically resets to `1` when the local date changes—generate an unguessable `token_id`, save the token, and return it with its position.

### Words you should know
- **Unguessable ID (`secrets.token_urlsafe`)** — a random secret-like link ID so another visitor cannot guess someone else's token URL by typing `/t/2` or `/t/3`.
- **Input validation** — checking user input early (length, empty strings, email format) before saving anything.

### Where to find it in the code
- `backend/src/waitless/domain/service.py` — `QueueService.join_queue` and input validators.
- `backend/tests/test_join_queue.py` — tests for numbering, midnight reset, paused/closed/full errors, and validation.

## Part 1.5 — Staff actions and the state machine
### What we built (in simple words)
Think of traffic lights: green cannot jump straight to red without yellow, and a doctor's room only sees one patient at a time. We wrote a strict rulebook (`ALLOWED_TRANSITIONS`) for how a token moves through `WAITING → CALLED → SERVING → COMPLETED` (plus `SKIPPED`, `recall`, and `CANCELLED`), and added all six staff/visitor actions to `QueueService`.

### How it works, step by step
1. `ALLOWED_TRANSITIONS` defines every legal move; anything else raises `InvalidTransitionError`.
2. `_ensure_no_active_token()` checks that no token in the queue is already `CALLED` or `SERVING` before `call_next` or `recall` brings up the next person.
3. `_transition()` checks the rulebook, records timestamps (`called_at`, `started_at`, `completed_at`), and passes `expected_status` to `repo.save_token()` so two simultaneous clicks cannot overwrite each other silently.
4. Every staff action checks `queue.owner_id == owner_id`, blocking strangers with `ForbiddenError`.

### Words you should know
- **State machine** — a diagram/table of allowed states and legal arrows between them so objects can never enter impossible states.
- **Conditional write (`expected_status`)** — telling storage "save this change ONLY if the status hasn't changed since I read it."

### Where to find it in the code
- `backend/src/waitless/domain/service.py` — `ALLOWED_TRANSITIONS`, `call_next`, `start_serving`, `complete`, `skip`, `recall`, `cancel`.
- `backend/tests/test_state_machine.py` — table-driven tests for every valid and invalid transition.

## Part 1.6 — Priority tokens and fair ordering
### What we built (in simple words)
At a hospital or bank, elderly or emergency visitors sometimes need priority—without interrupting whoever is already talking to the doctor or clerk. We added a sorting helper so priority tokens move ahead of normal `WAITING` tokens, while keeping their own first-come-first-served order, and added `get_position(token)` to tell each visitor their live place in line.

### How it works, step by step
1. `_waiting_sort_key` orders waiting tokens by `(not token.is_priority, token.number)`. Because `False < True` in Python, `is_priority=True` (`False`) sorts before `is_priority=False` (`True`), and ties break by lower `number`.
2. `call_next` picks `ordered_waiting_tokens(...)[0]` instead of simply `min(number)`.
3. Because `CALLED` and `SERVING` tokens are not in the `WAITING` list, a priority joiner never kicks out someone currently at the counter.
4. `get_position(token)` returns `0` when a token is `CALLED`, `SERVING`, or finished, and `1..N` while waiting.

### Words you should know
- **Tuple sort key** — sorting by `(primary_rule, tie_breaker)` so priority goes first and daily ticket number breaks ties fairly.
- **Self-reported priority trade-off** — visitors can tick "priority" when joining, so real clinics verify eligibility (ID/medical need) at the counter when calling them.

### Where to find it in the code
- `backend/src/waitless/domain/service.py` — `ordered_waiting_tokens()` and `QueueService.get_position()`.
- `backend/tests/test_priority_and_position.py` — tests for priority ordering and active-token protection.

## Part 1.7 — Wait time estimate (ETA)
### What we built (in simple words)
Visitors hate guessing how long they will wait. Imagine watching the last 10 customers leave a counter and timing how long each took—then multiplying that typical time by how many people are ahead of you. If nobody has finished yet today, we fall back to the queue's default speed (like 5 minutes per person). And to stop one rare 90-minute appointment from ruining everyone's estimate, we use the **median** (middle value) instead of a plain average.

### How it works, step by step
1. `average_service_minutes(queue, today_completed_tokens)` filters completed tokens with valid `started_at` and `completed_at`, takes the most recent 10, and returns `statistics.median(...)` (or `queue.default_service_minutes` if empty).
2. `estimate_wait_minutes(position, average_minutes, has_active_token=...)` returns `0` when `position <= 0`, and otherwise rounds up `(people_ahead) * average_minutes` with `math.ceil`.
3. `join_queue()` uses both helpers to return `estimated_wait_minutes` right away.

### Words you should know
- **Median** — the middle number when values are sorted; one huge 90-minute outlier does not drag it up like a plain average does.
- **Fallback** — a safe backup value (`default_service_minutes`) used before real data exists at the start of the day.

### Where to find it in the code
- `backend/src/waitless/domain/eta.py` — `average_service_minutes()` and `estimate_wait_minutes()`.
- `docs/decisions/002-eta-median.md` — ADR explaining why we chose rolling median.
- `backend/tests/test_eta.py` — tests for empty data, last-10 window, 90-min outlier, and rounding.

## Part 1.8 — Queue-level views and stats
### What we built (in simple words)
Different people need different windows into the same queue: a visitor wants to know "how many people are ahead of me?", the waiting-room TV wants "Now serving: A-001", and the clinic staff want to create queues, pause joining during lunch, and see how many patients were served today. We added read views (`get_queue_status`, `get_token_status`, `list_today_tokens`, `get_today_summary`) and queue management (`create_queue`, `list_my_queues`, `set_queue_status`, `update_queue`) with strict owner checks.

### How it works, step by step
1. `create_queue()` validates prefix (1–3 letters), timezone, and limits, and generates a `Queue` owned by `owner_id`.
2. `get_queue_status()` returns public info (`now_serving`, `next_up` codes, `waiting_count`, ETA) without any visitor names or emails.
3. `get_token_status()` computes a single visitor's live `position`, `estimated_wait_minutes`, and `is_your_turn` flag.
4. `list_today_tokens()`, `get_today_summary()`, `set_queue_status()`, and `update_queue()` all run `_require_owner()` so one staff member can never view or modify another's queue.

### Words you should know
- **View / DTO (Data Transfer Object)** — a focused return object shaped specifically for one caller (public screen vs. visitor vs. staff) instead of dumping raw database records.
- **Authorization (owner check)** — verifying *who owns* a resource before allowing a read or change.

### Where to find it in the code
- `backend/src/waitless/domain/service.py` — `QueueStatusView`, `TokenStatusView`, `TodaySummaryView`, and management/view methods.
- `backend/tests/test_queue_views_and_management.py` — tests covering creation, updates, ownership checks, and all view summaries.

## Part 1.9 — Tiny demo + explanation
### What we built (in simple words)
To prove the whole "brain" works together without any web browser or cloud account, we built a small text demo (`backend/scripts/demo_cli.py`). It creates a clinic queue, joins 5 visitors (including a priority senior citizen), serves the priority visitor in 4 minutes, calls the next visitor, and prints everyone's updated position, wait time, and daily summary.

### How it works, step by step
1. `demo_cli.py` wires `QueueService` with `InMemoryRepository` and `FakeClock`.
2. Five visitors join; priority visitor `A-004 Dev (Senior)` jumps to position 1.
3. Staff calls next (`A-004`), starts serving, advances the fake clock by 4 minutes, and completes `A-004`.
4. The ETA automatically updates from the 5-minute default to `4.0` minutes for `A-002`, `A-003`, and `A-005`.

### Words you should know
- **End-to-end walkthrough** — running multiple features together in sequence (create → join → call → start → complete → summary) to see the whole flow work.

### Where to find it in the code
- `backend/scripts/demo_cli.py` — runnable Phase 1 CLI demo.

---

## Interview questions & simple answers

### Q1. What is a state machine? Why did we model a token as one? *(Concept)*
**Answer:** A state machine is a fixed set of states plus a rulebook saying which moves between states are legal. In WaitLess (`ALLOWED_TRANSITIONS` in `domain/service.py`), a token can go `WAITING → CALLED → SERVING → COMPLETED` (or `SKIPPED`/`CANCELLED`), which prevents bugs like completing a `WAITING` token that was never called or recalling a `COMPLETED` token.

### Q2. Why keep business rules separate from the database and web code? *(About our project)*
**Answer:** Everything inside `backend/src/waitless/domain/` is pure Python with zero `boto3` or HTTP imports. That lets all 72 backend unit tests run in under a second locally without AWS, and lets us reuse the exact same `QueueService` with both our Phase 2 local dev server and AWS Lambda.

### Q3. What is the repository pattern? What do we gain from it? *(Concept)*
**Answer:** The repository pattern puts all database operations behind a shared contract (`QueueRepository` in `repositories/base.py`). Our `QueueService` only talks to that interface, so we can run locally with `InMemoryRepository` now and swap in `DynamoRepository` in Phase 2 without changing a single line of business logic.

### Q4. Why do we pass a clock into the service instead of calling `datetime.now()`? *(About our project)*
**Answer:** In `QueueService(repo, clock)`, injecting `FakeClock` lets tests jump straight to `18:30 UTC` (midnight IST) or fast-forward 4 minutes of consultation time without sleeping or waiting for real midnight. It makes time-based bugs easy to test deterministically.

### Q5. Explain how the wait-time estimate works. What are its weaknesses? How would you improve it? *(About our project)*
**Answer:** `average_service_minutes()` in `domain/eta.py` takes the rolling median of the last 10 completed tokens' `completed_at - started_at` durations (falling back to `queue.default_service_minutes` when none are done yet), and `estimate_wait_minutes()` multiplies people ahead by that median and rounds up. Its weakness is that a single median doesn't know if afternoons are slower than mornings or if one doctor takes a break; we can improve it in Phase 8 using hour-of-day history.

### Q6. How do priority tokens work, and how could someone abuse them? *(About our project)*
**Answer:** `ordered_waiting_tokens()` sorts `WAITING` tokens by `(not token.is_priority, token.number)`, so priority visitors jump ahead of normal waiting tokens while never displacing someone already `CALLED` or `SERVING`. Since anyone could tick the priority box online, real clinics must verify eligibility (such as age or medical need) at the counter when calling them.

### Q7. Why do token numbers restart every day, and how do we decide "today" for a clinic in India? *(About our project)*
**Answer:** Clinics want simple daily slips like `A-001, A-002...` each morning rather than `A-48291`. `queue_date_for(now, queue.timezone)` converts UTC into the queue's local timezone (default `Asia/Kolkata`) using `zoneinfo`, so the date flips at midnight IST (`18:30 UTC`) rather than UTC midnight.

### Q8. What happens if two staff members click "Call next" at the same moment? *(What if / scenario)*
**Answer:** In our `InMemoryRepository` (and in DynamoDB in Phase 2), `save_token(updated, expected_status=token.status)` checks that the token is still `WAITING` when saving; the second concurrent request fails with `ConflictError` instead of giving two staff the same token.

### Q9. What is a unit test? What is the difference from an integration test? *(Concept)*
**Answer:** A unit test checks one small piece of logic in isolation (for example `test_eta.py` testing `estimate_wait_minutes()` with `FakeClock`). An integration test checks multiple real parts working together—like testing `QueueService` wired to real `DynamoRepository` (via `moto`) or API handlers wired to storage in Phase 2.

### Q10. What is a dataclass and an enum in Python, and why did we use them? *(Concept)*
**Answer:** `@dataclass` automatically builds clean data objects like `Queue` and `Token` without repetitive constructor code, while `StrEnum` restricts fields like `QueueStatus` and `TokenStatus` to fixed valid words (`OPEN`, `PAUSED`, `CLOSED`, `WAITING`, etc.) so typos fail fast.

### Q11. How do you test code that depends on the current time? *(What if / scenario)*
**Answer:** Never call `datetime.now()` directly inside domain logic. Instead, inject a `Clock` interface (`common/clock.py`) and pass `FakeClock` in tests so you can `set()` or `advance()` time across midnight boundaries or service durations reproducibly.

### Q12. If the queue is empty and staff press "Call next", what should happen and why? *(About our project)*
**Answer:** `QueueService.call_next()` returns `None` instead of crashing or changing any state. Clicking "Call next" when nobody is waiting is a normal everyday situation at a counter, so the API and UI can simply tell the staff member "Nobody is waiting."

---

## 30-second pitch for this phase
> "In Phase 1, I built WaitLess's pure-Python queue engine with zero cloud dependencies so it's fast and easy to test. It models tokens as a strict state machine (`WAITING → CALLED → SERVING → COMPLETED`, plus `SKIPPED` and `CANCELLED`), resets numbering at each queue's local midnight (`Asia/Kolkata`), supports priority ordering without interrupting active visitors, estimates wait times using a rolling median to resist outliers, and hits 97% statement coverage across `domain/`."
