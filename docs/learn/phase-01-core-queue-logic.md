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
