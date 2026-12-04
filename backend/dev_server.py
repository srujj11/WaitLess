"""Local HTTP development server bridging stdlib http.server to Lambda handlers."""

from __future__ import annotations

import argparse
import os
import re
import sys
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from waitless.common.clock import Clock  # noqa: E402
from waitless.common.http import error_response  # noqa: E402
from waitless.common.wiring import get_repository, wire  # noqa: E402
from waitless.domain.models import Queue  # noqa: E402
from waitless.handlers.public import lambda_handler as public_handler  # noqa: E402
from waitless.handlers.staff import lambda_handler as staff_handler  # noqa: E402

_PUBLIC_ROUTES = (
    ("GET", re.compile(r"^/queues/[^/]+$")),
    ("POST", re.compile(r"^/queues/[^/]+/tokens$")),
    ("GET", re.compile(r"^/tokens/[^/]+$")),
    ("POST", re.compile(r"^/tokens/[^/]+/cancel$")),
)


def _is_public_route(method: str, path: str) -> bool:
    if method == "OPTIONS":
        return True
    return any(
        route_method == method and pattern.match(path)
        for route_method, pattern in _PUBLIC_ROUTES
    )


def seed_demo_data() -> dict[str, object]:
    """Populate a demo queue and initial waiting tokens in memory."""
    repo = get_repository()
    clock = Clock()
    queue = Queue(
        queue_id="demo-clinic",
        owner_id="dev-staff-1",
        name="Dr. Rao",
        org_name="City Clinic",
        prefix="A",
        created_at=clock.now(),
    )
    repo.save_queue(queue)
    svc = wire(repo=repo, clock=clock)
    t1 = svc.join_queue(queue.queue_id, "Asha").token
    t2 = svc.join_queue(queue.queue_id, "Bala").token
    t3 = svc.join_queue(queue.queue_id, "Dev (Senior)", is_priority=True).token
    return {
        "queueId": queue.queue_id,
        "ownerId": queue.owner_id,
        "tokens": [t1.display_code, t2.display_code, t3.display_code],
    }


class WaitLessRequestHandler(BaseHTTPRequestHandler):
    """Translates HTTP requests into API Gateway HTTP API v2 events."""

    def _dispatch(self) -> None:
        parsed = urlparse(self.path)
        content_length = int(self.headers.get("Content-Length", "0") or "0")
        raw_body = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else ""

        query_params = {
            k: vals[-1] for k, vals in parse_qs(parsed.query).items() if vals
        }
        event = {
            "rawPath": parsed.path,
            "queryStringParameters": query_params,
            "headers": {k: v for k, v in self.headers.items()},
            "requestContext": {
                "requestId": uuid.uuid4().hex[:12],
                "http": {"method": self.command, "path": parsed.path},
            },
            "body": raw_body,
            "isBase64Encoded": False,
        }

        if _is_public_route(self.command, parsed.path):
            resp = public_handler(event, None)
        elif parsed.path == "/health" and self.command == "GET":
            resp = {
                "statusCode": 200,
                "headers": {"Content-Type": "application/json"},
                "body": '{"status":"ok"}',
            }
        elif (
            parsed.path == "/queues"
            or parsed.path == "/my/queues"
            or parsed.path.startswith("/queues/")
            or parsed.path.startswith("/tokens/")
        ):
            resp = staff_handler(event, None)
        else:
            resp = error_response(
                404, "NOT_FOUND", f"Route not found: {self.command} {parsed.path}"
            )

        status = int(resp.get("statusCode", 200))
        self.send_response(status)
        for header_name, header_val in (resp.get("headers") or {}).items():
            self.send_header(header_name, header_val)
        self.end_headers()
        body_text = resp.get("body") or ""
        if body_text:
            self.wfile.write(body_text.encode("utf-8"))

    def do_GET(self) -> None:  # noqa: N802
        self._dispatch()

    def do_POST(self) -> None:  # noqa: N802
        self._dispatch()

    def do_PATCH(self) -> None:  # noqa: N802
        self._dispatch()

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._dispatch()

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        # Structured JSON logs are already emitted by common.logging
        del format, args


def create_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    """Configure dev env defaults and build the HTTP server."""
    os.environ.setdefault("STORAGE_BACKEND", "memory")
    os.environ.setdefault("AUTH_MODE", "dev")
    os.environ.setdefault("CORS_ORIGIN", "http://localhost:5173")
    return ThreadingHTTPServer((host, port), WaitLessRequestHandler)


def seed_demo_history() -> int:
    """Seed a separate synthetic [DEMO DATA] history queue into memory for analytics."""
    scripts_dir = Path(__file__).resolve().parents[1]
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    from scripts.seed_history import seed_history

    _, created = seed_history(
        get_repository(),
        queue_id="demo-analytics",
        owner_id="dev-staff-1",
        queue_name="Dr. Rao Analytics [DEMO DATA]",
    )
    return len(created)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run WaitLess local dev API server.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--seed", action="store_true", help="Seed a demo clinic queue")
    parser.add_argument(
        "--seed-history",
        action="store_true",
        help="Seed a [DEMO DATA] 7-day analytics queue",
    )
    args = parser.parse_args()

    server = create_server(host=args.host, port=args.port)
    if args.seed:
        seeded = seed_demo_data()
        print(
            f"Seeded queue '{seeded['queueId']}' (owner: {seeded['ownerId']}, "
            f"tokens: {', '.join(seeded['tokens'])})"
        )
    if args.seed_history:
        total = seed_demo_history()
        print(f"Seeded {total} synthetic [DEMO DATA] tokens for 'demo-analytics'.")
    print(f"WaitLess dev server listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down dev server.")
        server.server_close()


if __name__ == "__main__":
    main()
