import sys
from pathlib import Path
from threading import Thread

import pytest

from dev_server import create_server, seed_demo_data
from waitless.common.wiring import reset_memory_repo

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.smoke_test import run_smoke_test  # noqa: E402


def test_smoke_test_passes_against_local_dev_server(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("STORAGE_BACKEND", "memory")
    monkeypatch.setenv("AUTH_MODE", "dev")
    reset_memory_repo()

    server = create_server(host="127.0.0.1", port=0)
    seed_demo_data()
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        results = run_smoke_test(
            f"http://127.0.0.1:{server.server_port}",
            "demo-clinic",
        )
        assert len(results) == 5
        assert all(line.startswith("PASS ") for line in results)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
