"""Text CLI walkthrough of WaitLess core queue logic (no cloud or DB required)."""

import sys
from datetime import UTC, datetime
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from waitless.common.clock import FakeClock  # noqa: E402
from waitless.domain.service import QueueService  # noqa: E402
from waitless.repositories.memory import InMemoryRepository  # noqa: E402


def main() -> None:
    """Run a deterministic end-to-end queue walkthrough and print the output."""
    clock = FakeClock(datetime(2026, 12, 2, 4, 30, tzinfo=UTC))  # 10:00 IST
    repo = InMemoryRepository()
    service = QueueService(repo, clock)

    queue = service.create_queue(
        owner_id="staff-1",
        name="Dr. Rao OPD",
        org_name="City Clinic",
        prefix="A",
        default_service_minutes=5,
    )
    print(f"Created queue: {queue.org_name} - {queue.name} ({queue.queue_id})")

    visitors = [
        ("Asha", False),
        ("Bala", False),
        ("Cara", False),
        ("Dev (Senior)", True),
        ("Esha", False),
    ]
    joined_tokens = []
    for name, is_priority in visitors:
        res = service.join_queue(queue.queue_id, name, is_priority=is_priority)
        joined_tokens.append(res.token)
        tag = " [PRIORITY]" if res.token.is_priority else ""
        print(
            f"Joined: {res.token.display_code} {res.token.visitor_name}{tag} "
            f"-> pos {res.position}, ETA {res.estimated_wait_minutes}m"
        )

    print("\n--- Staff calls next (priority Dev should go first) ---")
    called = service.call_next(queue.queue_id, "staff-1")
    assert called is not None
    print(f"Now serving: {called.display_code} ({called.visitor_name}) [{called.status}]")

    clock.advance(minutes=1)
    serving = service.start_serving(called.token_id, "staff-1")
    print(f"Started: {serving.display_code} [{serving.status}]")

    clock.advance(minutes=4)
    done = service.complete(called.token_id, "staff-1")
    print(f"Completed: {done.display_code} [{done.status}] after 4m")

    print("\n--- Next person in line ---")
    next_called = service.call_next(queue.queue_id, "staff-1")
    assert next_called is not None
    print(f"Called next: {next_called.display_code} ({next_called.visitor_name})")

    print("\n--- Updated positions & ETAs for remaining waiting visitors ---")
    for token in joined_tokens:
        view = service.get_token_status(token.token_id)
        if view.token.status.value == "WAITING":
            print(
                f"{view.token.display_code} ({view.token.visitor_name}): "
                f"pos {view.position}, ETA {view.estimated_wait_minutes}m"
            )

    summary = service.get_today_summary(queue.queue_id, "staff-1")
    print(
        f"\nToday summary ({summary.queue_date}): "
        f"served={summary.served}, called={summary.called}, "
        f"waiting={summary.waiting}, median_service={summary.average_service_minutes}m"
    )


if __name__ == "__main__":
    main()
