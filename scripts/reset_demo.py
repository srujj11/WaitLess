"""Reset and re-seed the WaitLess demo queue safely (local or DynamoDB with prompt).

Usage:
  # Local in-memory verification / preview
  python scripts/reset_demo.py

  # Cloud DynamoDB reset (deletes demo-clinic tokens today and re-seeds; prompts first)
  python scripts/reset_demo.py --cloud --queue-id demo-clinic
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import UTC
from pathlib import Path

BACKEND_SRC = Path(__file__).resolve().parents[1] / "backend" / "src"
ROOT_DIR = Path(__file__).resolve().parents[1]
for path in (BACKEND_SRC, ROOT_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from scripts.seed_history import seed_history  # noqa: E402

from waitless.common.clock import Clock  # noqa: E402
from waitless.domain.models import Queue, QueueStatus  # noqa: E402
from waitless.domain.queue_day import queue_date_for  # noqa: E402
from waitless.domain.service import QueueService  # noqa: E402
from waitless.repositories.base import QueueRepository  # noqa: E402
from waitless.repositories.dynamodb import DynamoRepository  # noqa: E402
from waitless.repositories.memory import InMemoryRepository  # noqa: E402


def _delete_cloud_day_tokens(repo: DynamoRepository, queue_id: str, queue_date: str) -> int:
    """Remove today's items for `queue_id#queue_date` in DynamoDB."""
    day_key = f"{queue_id}#{queue_date}"
    existing = repo.list_tokens(queue_id, queue_date)
    for token in existing:
        repo._tokens.delete_item(Key={"queueDay": day_key, "number": token.number})  # noqa: SLF001
    repo._counters.delete_item(Key={"counterKey": day_key})  # noqa: SLF001
    return len(existing)


def reset_and_seed_demo(
    repo: QueueRepository,
    *,
    queue_id: str = "demo-clinic",
    owner_id: str = "dev-staff-1",
    include_history: bool = True,
) -> dict[str, object]:
    """Ensure a clean OPEN demo queue with 3 starter visitors + optional 7d history."""
    clock = Clock()
    today = queue_date_for(clock.now(), "Asia/Kolkata")
    removed = 0
    if isinstance(repo, DynamoRepository):
        removed = _delete_cloud_day_tokens(repo, queue_id, today)

    queue = Queue(
        queue_id=queue_id,
        owner_id=owner_id,
        name="Dr. Rao",
        org_name="City Clinic",
        prefix="A",
        status=QueueStatus.OPEN,
        timezone="Asia/Kolkata",
        default_service_minutes=5,
        max_waiting=100,
        grace_minutes=5,
        created_at=clock.now().astimezone(UTC),
    )
    repo.save_queue(queue)

    svc = QueueService(repo, clock)
    t1 = svc.join_queue(queue.queue_id, "Asha").token
    t2 = svc.join_queue(queue.queue_id, "Bala").token
    t3 = svc.join_queue(queue.queue_id, "Dev (Senior)", is_priority=True).token

    history_count = 0
    if include_history:
        _, history_tokens = seed_history(
            repo,
            queue_id="demo-analytics",
            owner_id=owner_id,
            queue_name="Dr. Rao Analytics [DEMO DATA]",
        )
        history_count = len(history_tokens)

    return {
        "queueId": queue.queue_id,
        "removedTodayTokens": removed,
        "seededTokens": [t1.display_code, t2.display_code, t3.display_code],
        "analyticsTokens": history_count,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Reset and re-seed WaitLess demo queue.")
    parser.add_argument("--queue-id", default="demo-clinic", help="Target demo queue ID")
    parser.add_argument("--owner-id", default="dev-staff-1", help="Owner ID for queue")
    parser.add_argument(
        "--cloud",
        action="store_true",
        help="Apply reset directly against AWS DynamoDB tables",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Confirm cloud reset non-interactively",
    )
    parser.add_argument(
        "--no-history",
        action="store_true",
        help="Skip seeding the 7-day demo-analytics queue",
    )
    args = parser.parse_args(argv)

    if args.cloud and not args.yes:
        reply = input(
            f"Reset today's tokens for '{args.queue_id}' in DynamoDB "
            f"(table: {os.environ.get('WAITLESS_TOKENS_TABLE', 'waitless-tokens')})? [y/N]: "
        ).strip().lower()
        if reply not in {"y", "yes"}:
            print("Aborted.")
            return 1

    repo: QueueRepository = DynamoRepository() if args.cloud else InMemoryRepository()
    summary = reset_and_seed_demo(
        repo,
        queue_id=args.queue_id,
        owner_id=args.owner_id,
        include_history=not args.no_history,
    )
    print(
        f"Demo reset ready: queue={summary['queueId']} "
        f"tokens={summary['seededTokens']} "
        f"analytics={summary['analyticsTokens']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
