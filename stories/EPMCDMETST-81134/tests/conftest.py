"""Shared fixtures for EPMCDMETST-81134 test suite."""
from __future__ import annotations

import socket
import tempfile
import threading
import time
from pathlib import Path

import pytest


@pytest.fixture
def tmp_output_dir(tmp_path: Path) -> Path:
    out = tmp_path / "output"
    out.mkdir()
    return out


# ---------------------------------------------------------------------------
# Live-server fixture (session-scoped) — used by Playwright tests
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def live_server_url(tmp_path_factory):
    """Start uvicorn on a free port and return the base URL."""
    import src.api as _api
    import src.db as _db
    import uvicorn

    db_dir = tmp_path_factory.mktemp("db_session")
    runs_dir = tmp_path_factory.mktemp("runs_session")
    # Patch module-level globals before the server thread reads them
    _db.DB_PATH = db_dir / "test.db"
    _api.RUNS_DIR = runs_dir

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    config = uvicorn.Config("src.api:app", host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    base = f"http://127.0.0.1:{port}"
    deadline = time.time() + 15
    while time.time() < deadline:
        try:
            import httpx
            httpx.get(base + "/", timeout=1)
            break
        except Exception:
            time.sleep(0.1)
    else:
        raise RuntimeError("uvicorn did not start in time")

    yield base

    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture(scope="session")
def base_url(live_server_url):
    """pytest-playwright picks this up automatically."""
    return live_server_url


@pytest.fixture
def sample_activities() -> list[dict]:
    return [
        {
            "name": "Collect application",
            "description": "Gather applicant data",
            "automation_level": "Fully automated",
            "ai_candidate": "Yes — extracts fields from forms",
            "notes": "CRM; Policy Admin System. Some notes.",
        },
        {
            "name": "Underwrite risk",
            "description": "Assess risk level",
            "automation_level": "Semi-automated",
            "ai_candidate": "Yes — scores risk factors",
            "notes": "Underwriting Engine.",
        },
        {
            "name": "Sign policy",
            "description": "Customer wet signature",
            "automation_level": "Manual",
            "ai_candidate": "No — legal requirement",
            "notes": "",
        },
    ]
