"""Generate deterministic synthetic historical queue data (clearly marked DEMO DATA).

Usage:
  # Local dry-run preview or dev output (prints generated summary)
  python scripts/seed_history.py --days 7

  # Write directly into AWS DynamoDB tables (prompts for confirmation)
  python scripts/seed_history.py --cloud --days 7
"""

from __future__ import annotations

import argparse
import os
import random
import sys
import uuid
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

BACKEND_SRC = Path(__file__).resolve().parents[1] / "backend" / "src"
if str(BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(BACKEND_SRC))

from waitless.domain.analytics import compute_queue_analytics  # noqa: E402
from waitless.domain.models import (  # noqa: E402
    Queue,
    QueueStatus,
    Token,
    TokenStatus,
    display_code,
)
from waitless.repositories.base import QueueRepository  # noqa: E402
from waitless.repositories.dynamodb import DynamoRepository  # noqa: E402
from waitless.repositories.memory import InMemoryRepository  # noqa: E402

_SAMPLE_NAMES = (
    "Aarav",
    "Ananya",
    "Bharat",
    "Chitra",
    "Dev",
    "Esha",
    "Farhan",
    "Gauri",
    "Harsh",
    "Isha",
)


def _hourly_arrivals(hour: int, rng: random.Random) -> int:
    """Return realistic clinic arrival counts: morning rush, lunch dip, afternoon steady."""
    if hour in (9, 10, 11):
        return rng.randint(5, 8)
    if hour == 12:
        return rng.randint(3, 5)
    if hour == 13:
        return rng.randint(0, 2)  # Lunch dip
    if hour in (14, 15, 16):
        return rng.randint(2, 5)
    if hour == 17:
        return rng.randint(1, 3)
    return 0


def seed_history(
    repo: QueueRepository,
    *,
    queue_id: str = "demo-clinic",
    owner_id: str = "dev-staff-1",
    queue_name: str = "Dr. Rao [DEMO DATA]",
    org_name: str = "City Clinic (Demo)",
    prefix: str = "A",
    timezone: str = "Asia/Kolkata",
    days: int = 7,
    end_date: date | None = None,
    seed: int = 42,
) -> tuple[Queue, list[Token]]:
    """Populate synthetic historical tokens labeled [DEMO DATA] for `days` days."""
    if "[DEMO DATA]" not in queue_name:
        queue_name = f"{queue_name} [DEMO DATA]"

    rng = random.Random(seed)
    tz = ZoneInfo(timezone)
    final_day = end_date or datetime.now(tz).date()
    first_day = final_day - timedelta(days=days - 1)

    existing = repo.get_queue(queue_id)
    if existing is None:
        queue = Queue(
            queue_id=queue_id,
            owner_id=owner_id,
            name=queue_name,
            org_name=org_name,
            prefix=prefix,
            status=QueueStatus.OPEN,
            timezone=timezone,
            default_service_minutes=5,
            max_waiting=100,
            grace_minutes=5,
            created_at=datetime.combine(first_day, time(8, 30), tzinfo=tz).astimezone(UTC),
        )
        repo.save_queue(queue)
    else:
        queue = existing

    created_tokens: list[Token] = []
    for day_offset in range(days):
        day = first_day + timedelta(days=day_offset)
        day_str = day.isoformat()
        day_tokens: list[Token] = []
        for hour in range(9, 18):
            count = _hourly_arrivals(hour, rng)
            for _ in range(count):
                minute = rng.randint(0, 59)
                created_local = datetime.combine(day, time(hour, minute), tzinfo=tz)
                created_utc = created_local.astimezone(UTC)

                is_rush = hour in (9, 10, 11)
                roll = rng.random()
                if roll < 0.12:
                    status = TokenStatus.SKIPPED
                elif roll < 0.18:
                    status = TokenStatus.CANCELLED
                else:
                    status = TokenStatus.COMPLETED

                wait_mins = (
                    rng.uniform(8.0, 22.0) if is_rush else rng.uniform(2.0, 10.0)
                )
                service_mins = rng.uniform(3.0, 8.5)
                called_at = (
                    created_utc + timedelta(minutes=wait_mins)
                    if status in (TokenStatus.COMPLETED, TokenStatus.SKIPPED)
                    else None
                )
                started_at = called_at if status == TokenStatus.COMPLETED else None
                completed_at = (
                    started_at + timedelta(minutes=service_mins)
                    if started_at is not None
                    else None
                )
                day_tokens.append(
                    Token(
                        token_id=f"tok_demo_{day_str}_{uuid.UUID(int=rng.getrandbits(128)).hex[:8]}",
                        queue_id=queue.queue_id,
                        queue_date=day_str,
                        number=0,
                        display_code="PENDING",
                        visitor_name=rng.choice(_SAMPLE_NAMES),
                        visitor_email=None,
                        is_priority=rng.random() < 0.15,
                        status=status,
                        created_at=created_utc,
                        called_at=called_at,
                        started_at=started_at,
                        completed_at=completed_at,
                    )
                )

        # Assign monotonic token numbers in chronological arrival order
        day_tokens.sort(key=lambda t: t.created_at)
        for token in day_tokens:
            num = repo.next_token_number(queue.queue_id, day_str)
            numbered = Token(
                token_id=token.token_id,
                queue_id=token.queue_id,
                queue_date=token.queue_date,
                number=num,
                display_code=display_code(queue.prefix, num),
                visitor_name=token.visitor_name,
                visitor_email=None,
                is_priority=token.is_priority,
                status=token.status,
                created_at=token.created_at,
                called_at=token.called_at,
                started_at=token.started_at,
                completed_at=token.completed_at,
            )
            repo.save_token(numbered)
            created_tokens.append(numbered)

    return queue, created_tokens


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Seed synthetic [DEMO DATA] history for WaitLess analytics."
    )
    parser.add_argument("--queue-id", default="demo-clinic", help="Queue ID to populate")
    parser.add_argument("--owner-id", default="dev-staff-1", help="Owner ID if creating queue")
    parser.add_argument("--days", type=int, default=7, help="Number of historical days (1-14)")
    parser.add_argument(
        "--cloud",
        action="store_true",
        help="Write directly to AWS DynamoDB tables instead of local in-memory dry run",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip interactive confirmation when --cloud is passed",
    )
    args = parser.parse_args(argv)

    if args.days < 1 or args.days > 14:
        print("Error: --days must be between 1 and 14", file=sys.stderr)
        return 1

    if args.cloud and not args.yes:
        reply = input(
            f"Write synthetic [DEMO DATA] for {args.days} days into DynamoDB "
            f"(table: {os.environ.get('WAITLESS_TOKENS_TABLE', 'waitless-tokens')})? [y/N]: "
        ).strip().lower()
        if reply not in {"y", "yes"}:
            print("Aborted.")
            return 1

    repo: QueueRepository = DynamoRepository() if args.cloud else InMemoryRepository()
    queue, tokens = seed_history(
        repo,
        queue_id=args.queue_id,
        owner_id=args.owner_id,
        days=args.days,
    )

    by_day: dict[str, list[Token]] = {}
    for t in tokens:
        by_day.setdefault(t.queue_date, []).append(t)
    summary = compute_queue_analytics(
        sorted(by_day.items()),
        timezone=queue.timezone,
    )
    print(
        f"Seeded {len(tokens)} synthetic tokens across {args.days} days "
        f"for {queue.name} ({queue.queue_id})."
    )
    print(
        f"Totals: served={summary.totals.served}, skipped={summary.totals.skipped}, "
        f"no-show={summary.totals.no_show_rate}%, "
        f"avg wait={summary.totals.wait_stats.avg_minutes} min, "
        f"p90 wait={summary.totals.wait_stats.p90_minutes} min, "
        f"peak hours={summary.peak_hours}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
