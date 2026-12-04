"""Tests for scripts/reset_demo.py."""

import sys
from pathlib import Path

from waitless.repositories.memory import InMemoryRepository

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.reset_demo import main, reset_and_seed_demo  # noqa: E402


def test_reset_and_seed_demo_local() -> None:
    repo = InMemoryRepository()
    summary = reset_and_seed_demo(repo, include_history=True)
    assert summary["queueId"] == "demo-clinic"
    assert summary["seededTokens"] == ["A-001", "A-002", "A-003"]
    assert summary["analyticsTokens"] > 40
    assert main(["--no-history"]) == 0


def test_reset_demo_cloud_aborts_without_confirmation(monkeypatch) -> None:
    monkeypatch.setattr("builtins.input", lambda _prompt: "n")
    assert main(["--cloud"]) == 1
