"""Unit tests for realtime fan-out latency benchmark helpers."""

import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.realtime_load_test import (  # noqa: E402
    compute_latency_stats,
    format_markdown_table,
)


def test_compute_latency_stats_computes_min_median_p95_max() -> None:
    # 101 evenly spaced samples 0.0 .. 100.0 ms
    samples = [float(i) for i in range(101)]
    stats = compute_latency_stats(samples)

    assert stats.count == 101
    assert stats.min_ms == 0.0
    assert stats.median_ms == 50.0
    assert stats.p95_ms == 95.0
    assert stats.max_ms == 100.0

    table = format_markdown_table(stats, clients=100, queue_id="demo-clinic")
    assert "p95 | 95.00" in table
    assert "100 clients" in table


def test_compute_latency_stats_rejects_empty_input() -> None:
    with pytest.raises(ValueError, match="empty"):
        compute_latency_stats([])
