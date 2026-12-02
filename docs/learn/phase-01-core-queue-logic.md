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
