"""Tests for synthetic demo history generator (scripts/seed_history.py)."""

import sys
from datetime import date
from pathlib import Path

from waitless.domain.analytics import compute_queue_analytics
from waitless.repositories.memory import InMemoryRepository

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.seed_history import main, seed_history  # noqa: E402


def test_seed_history_marks_demo_data_and_generates_realistic_peaks() -> None:
    repo = InMemoryRepository()
    queue, tokens = seed_history(
        repo,
        queue_id="demo-clinic",
        days=7,
        end_date=date(2026, 5, 7),
        seed=42,
    )

    assert "[DEMO DATA]" in queue.name
    assert len(tokens) > 50

    by_day = {}
    for tok in tokens:
        by_day.setdefault(tok.queue_date, []).append(tok)
    assert len(by_day) == 7

    analytics = compute_queue_analytics(sorted(by_day.items()), timezone=queue.timezone)
    assert analytics.totals.served > 0
    assert analytics.totals.skipped > 0
    assert analytics.totals.wait_stats.p90_minutes >= analytics.totals.wait_stats.median_minutes
    # Morning rush hours (9-11) are busier than lunch dip (13)
    morning = sum(analytics.hourly[h].count for h in (9, 10, 11))
    lunch = analytics.hourly[13].count
    assert morning > lunch


def test_seed_history_cli_dry_run_and_cloud_confirmation_abort(monkeypatch) -> None:
    assert main(["--days", "3"]) == 0
    # Refuses --cloud without confirmation
    monkeypatch.setattr("builtins.input", lambda _prompt: "no")
    assert main(["--cloud", "--days", "3"]) == 1
