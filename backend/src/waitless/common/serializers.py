"""JSON serializers mapping domain objects and views to API payloads."""

from datetime import UTC, datetime
from typing import Any

from waitless.domain.analytics import (
    DailyAnalytics,
    DurationStats,
    QueueAnalytics,
    token_service_minutes,
    token_wait_minutes,
)
from waitless.domain.models import Queue, Token
from waitless.domain.service import (
    QueueStatusView,
    TodaySummaryView,
    TokenStatusView,
)


def _iso(dt: datetime | None) -> str | None:
    return dt.astimezone(UTC).isoformat() if dt is not None else None


def serialize_queue(queue: Queue) -> dict[str, Any]:
    """Serialize a Queue for staff management APIs."""
    return {
        "queueId": queue.queue_id,
        "ownerId": queue.owner_id,
        "name": queue.name,
        "orgName": queue.org_name,
        "prefix": queue.prefix,
        "status": queue.status.value,
        "timezone": queue.timezone,
        "defaultServiceMinutes": queue.default_service_minutes,
        "maxWaiting": queue.max_waiting,
        "graceMinutes": queue.grace_minutes,
        "createdAt": _iso(queue.created_at),
    }


def serialize_token_public(token: Token) -> dict[str, Any]:
    """Serialize a visitor's own token without exposing email addresses."""
    return {
        "tokenId": token.token_id,
        "queueId": token.queue_id,
        "queueDate": token.queue_date,
        "number": token.number,
        "displayCode": token.display_code,
        "visitorName": token.visitor_name,
        "isPriority": token.is_priority,
        "status": token.status.value,
        "createdAt": _iso(token.created_at),
        "calledAt": _iso(token.called_at),
        "startedAt": _iso(token.started_at),
        "completedAt": _iso(token.completed_at),
    }


def serialize_token_staff(token: Token) -> dict[str, Any]:
    """Serialize a token for authenticated staff views."""
    payload = serialize_token_public(token)
    payload["hasEmail"] = token.visitor_email is not None
    return payload


def serialize_queue_status(view: QueueStatusView) -> dict[str, Any]:
    """Serialize public queue info (never includes visitor names or emails)."""
    return {
        "queueId": view.queue_id,
        "name": view.name,
        "orgName": view.org_name,
        "prefix": view.prefix,
        "status": view.status.value,
        "nowServing": view.now_serving,
        "nowServingStatus": (
            view.now_serving_status.value if view.now_serving_status else None
        ),
        "nextUp": view.next_up,
        "waitingCount": view.waiting_count,
        "averageServiceMinutes": view.average_service_minutes,
        "estimatedWaitMinutes": view.estimated_wait_minutes,
    }


def serialize_token_status(view: TokenStatusView) -> dict[str, Any]:
    """Serialize live token status for a visitor."""
    payload = serialize_token_public(view.token)
    payload.update(
        {
            "queueName": view.queue_name,
            "orgName": view.org_name,
            "queueStatus": view.queue_status.value,
            "position": view.position,
            "estimatedWaitMinutes": view.estimated_wait_minutes,
            "isYourTurn": view.is_your_turn,
        }
    )
    return payload


def serialize_today_summary(summary: TodaySummaryView) -> dict[str, Any]:
    """Serialize daily staff summary counts."""
    return {
        "queueDate": summary.queue_date,
        "served": summary.served,
        "waiting": summary.waiting,
        "called": summary.called,
        "serving": summary.serving,
        "skipped": summary.skipped,
        "cancelled": summary.cancelled,
        "total": summary.total,
        "averageServiceMinutes": summary.average_service_minutes,
    }


def _serialize_duration_stats(stats: DurationStats) -> dict[str, Any]:
    return {
        "count": stats.count,
        "avgMinutes": stats.avg_minutes,
        "medianMinutes": stats.median_minutes,
        "p90Minutes": stats.p90_minutes,
    }


def _serialize_daily_analytics(day: DailyAnalytics) -> dict[str, Any]:
    return {
        "queueDate": day.queue_date,
        "total": day.total,
        "served": day.served,
        "skipped": day.skipped,
        "cancelled": day.cancelled,
        "noShowRate": day.no_show_rate,
        "waitStats": _serialize_duration_stats(day.wait_stats),
        "serviceStats": _serialize_duration_stats(day.service_stats),
    }


def serialize_analytics(
    analytics: QueueAnalytics,
    tokens: list[Token],
) -> dict[str, Any]:
    """Serialize multi-day analytics plus PII-free token timings for CSV export."""
    return {
        "days": analytics.days,
        "timezone": analytics.timezone,
        "totals": _serialize_daily_analytics(analytics.totals),
        "daily": [_serialize_daily_analytics(d) for d in analytics.daily],
        "hourly": [{"hour": b.hour, "count": b.count} for b in analytics.hourly],
        "peakHours": analytics.peak_hours,
        "tokens": [
            {
                "tokenId": t.token_id,
                "queueDate": t.queue_date,
                "displayCode": t.display_code,
                "status": t.status.value,
                "isPriority": t.is_priority,
                "createdAt": _iso(t.created_at),
                "calledAt": _iso(t.called_at),
                "startedAt": _iso(t.started_at),
                "completedAt": _iso(t.completed_at),
                "waitMinutes": (
                    round(w, 2) if (w := token_wait_minutes(t)) is not None else None
                ),
                "serviceMinutes": (
                    round(s, 2) if (s := token_service_minutes(t)) is not None else None
                ),
            }
            for t in tokens
        ],
    }
