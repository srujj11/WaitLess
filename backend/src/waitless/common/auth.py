"""Authentication extraction for API Gateway JWT claims and local dev mode."""

import os
from typing import Any

from waitless.common.errors import UnauthorizedError


def get_header(headers: dict[str, str] | None, name: str) -> str | None:
    """Look up an HTTP header case-insensitively."""
    if not headers:
        return None
    target = name.lower()
    for key, value in headers.items():
        if key.lower() == target:
            return value
    return None


def get_current_user(event: dict[str, Any]) -> str:
    """Return the authenticated user id (sub) or raise UnauthorizedError (401)."""
    auth_mode = os.environ.get("AUTH_MODE", "cognito").strip().lower()
    if auth_mode == "dev":
        user = get_header(event.get("headers"), "x-dev-user")
        if user and user.strip():
            return user.strip()
        raise UnauthorizedError("Missing X-Dev-User header")

    claims = (
        event.get("requestContext", {})
        .get("authorizer", {})
        .get("jwt", {})
        .get("claims", {})
    )
    sub = claims.get("sub") if isinstance(claims, dict) else None
    if isinstance(sub, str) and sub.strip():
        return sub.strip()
    raise UnauthorizedError("Authentication required")
