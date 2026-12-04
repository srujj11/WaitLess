"""EventBridge scheduled Lambda handler to auto-skip no-show CALLED tokens."""

from __future__ import annotations

from typing import Any

from waitless.common.logging import trace_lambda
from waitless.common.wiring import wire


def lambda_handler(_event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Run one no-show sweep pass across all OPEN queues."""
    with trace_lambda(route="schedule:sweeper", context=context):
        skipped = wire().sweep_expired_called_tokens()
        return {
            "skippedCount": len(skipped),
            "skippedTokenIds": [token.token_id for token in skipped],
        }
