"""WebSocket fan-out latency benchmark script for WaitLess.

Connects N WebSocket clients to the same queue, triggers a queue change via HTTP,
and measures min / median / p95 / max delivery latency across all listeners.

Requires `websockets` (`pip install websockets`) when run against a live `wss://`
endpoint. Pure percentile helpers can also be imported without `websockets`.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from urllib.parse import urlencode
from urllib.request import Request, urlopen


@dataclass(frozen=True, slots=True)
class LatencyStats:
    """Summary percentiles (in milliseconds) across WebSocket push deliveries."""

    count: int
    min_ms: float
    median_ms: float
    p95_ms: float
    max_ms: float


def _percentile(sorted_values: list[float], pct: float) -> float:
    """Compute percentile via linear interpolation on sorted values (0 <= pct <= 100)."""
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    pos = (pct / 100.0) * (len(sorted_values) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    frac = pos - lo
    return sorted_values[lo] * (1.0 - frac) + sorted_values[hi] * frac


def compute_latency_stats(samples_ms: Sequence[float]) -> LatencyStats:
    """Compute min, median (p50), p95, and max latency in milliseconds."""
    values = sorted(float(v) for v in samples_ms)
    if not values:
        raise ValueError("Cannot compute latency stats from empty sample list")
    return LatencyStats(
        count=len(values),
        min_ms=round(values[0], 2),
        median_ms=round(_percentile(values, 50.0), 2),
        p95_ms=round(_percentile(values, 95.0), 2),
        max_ms=round(values[-1], 2),
    )


def format_markdown_table(
    stats: LatencyStats,
    *,
    clients: int,
    queue_id: str,
) -> str:
    """Format benchmark output as a Markdown table ready for docs/benchmarks/realtime.md."""
    return "\n".join(
        [
            f"Fan-out benchmark for `{queue_id}` ({clients} clients, {stats.count} deliveries):",
            "",
            "| Metric | Value (ms) |",
            "| --- | ---: |",
            f"| Min | {stats.min_ms:.2f} |",
            f"| Median (p50) | {stats.median_ms:.2f} |",
            f"| p95 | {stats.p95_ms:.2f} |",
            f"| Max | {stats.max_ms:.2f} |",
        ]
    )


def _trigger_join_and_cancel(api_url: str, queue_id: str) -> None:
    """Trigger a real queue state mutation (join then cancel) and return once complete."""
    base = api_url.rstrip("/")
    join_req = Request(
        f"{base}/queues/{queue_id}/tokens",
        data=json.dumps({"visitorName": "Benchmark Probe"}).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Idempotency-Key": f"bench-{uuid.uuid4()}",
        },
        method="POST",
    )
    with urlopen(join_req, timeout=10) as resp:
        token_payload = json.loads(resp.read().decode("utf-8"))
    token_id = token_payload["tokenId"]
    cancel_req = Request(f"{base}/tokens/{token_id}/cancel", method="POST")
    with urlopen(cancel_req, timeout=10):
        pass


async def _wait_for_queue_update(ws: object, queue_id: str, timeout: float) -> float:
    deadline = time.perf_counter() + timeout
    while True:
        remaining = deadline - time.perf_counter()
        if remaining <= 0:
            raise TimeoutError(f"Timed out waiting for queue_updated on {queue_id}")
        raw = await asyncio.wait_for(ws.recv(), timeout=remaining)  # type: ignore[attr-defined]
        msg = json.loads(raw)
        if msg.get("type") == "queue_updated" and msg.get("queueId") == queue_id:
            return time.perf_counter()


async def run_fanout_benchmark(
    *,
    ws_url: str,
    api_url: str,
    queue_id: str,
    clients: int = 100,
    rounds: int = 3,
    timeout: float = 10.0,
) -> LatencyStats:
    """Open `clients` WebSocket listeners, mutate `queue_id`, and return latency stats."""
    try:
        import websockets  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "Install `websockets` (pip install websockets) to run live WebSocket benchmarks."
        ) from exc

    sep = "&" if "?" in ws_url else "?"
    target_ws = f"{ws_url}{sep}{urlencode({'queueId': queue_id})}"

    sockets = await asyncio.gather(
        *[websockets.connect(target_ws) for _ in range(clients)]
    )
    samples_ms: list[float] = []
    try:
        for _ in range(rounds):
            start = time.perf_counter()
            waiters = [
                asyncio.create_task(_wait_for_queue_update(ws, queue_id, timeout))
                for ws in sockets
            ]
            await asyncio.to_thread(_trigger_join_and_cancel, api_url, queue_id)
            arrival_times = await asyncio.gather(*waiters)
            for arrived in arrival_times:
                samples_ms.append((arrived - start) * 1000.0)
    finally:
        await asyncio.gather(*[ws.close() for ws in sockets], return_exceptions=True)

    return compute_latency_stats(samples_ms)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Measure WaitLess WebSocket fan-out latency")
    parser.add_argument("--ws-url", required=True, help="Deployed wss:// WebSocket URL")
    parser.add_argument("--api-url", required=True, help="Deployed https:// HTTP API URL")
    parser.add_argument("--queue-id", default="demo-clinic", help="Target queueId")
    parser.add_argument("--clients", type=int, default=100, help="Simultaneous listeners")
    parser.add_argument("--rounds", type=int, default=3, help="Mutation rounds to measure")
    parser.add_argument("--timeout", type=float, default=10.0, help="Per-round timeout (s)")
    args = parser.parse_args(argv)

    try:
        stats = asyncio.run(
            run_fanout_benchmark(
                ws_url=args.ws_url,
                api_url=args.api_url,
                queue_id=args.queue_id,
                clients=args.clients,
                rounds=args.rounds,
                timeout=args.timeout,
            )
        )
    except (OSError, RuntimeError, TimeoutError, ValueError) as exc:
        print(f"Benchmark failed: {exc}", file=sys.stderr)
        return 1

    print(format_markdown_table(stats, clients=args.clients, queue_id=args.queue_id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
