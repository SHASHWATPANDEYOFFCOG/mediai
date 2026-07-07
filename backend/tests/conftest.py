"""Shared fixtures. Also bootstraps sys.path so tests run even without `pip install -e`."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Disable the HTTP rate-limit middleware during tests. The limiter keeps per-client
# state for the whole session, so requests accumulated across many tests can trip a
# 429 in an unrelated test (flaky on fast CI). Set before the app is imported so the
# cached settings pick it up. The RateLimiter class itself is unit-tested directly.
os.environ.setdefault("MEDIAI_RATE_LIMIT_ENABLED", "false")

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

SAMPLE_PATH = BACKEND_DIR / "samples" / "sample_lab_report.txt"


@pytest.fixture(scope="session")
def sample_text() -> str:
    return SAMPLE_PATH.read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def reference_service():
    from app.services.extraction import get_reference_service

    return get_reference_service()


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)


@pytest.fixture
def auth_client(client):
    from app.config import get_settings

    settings = get_settings()
    resp = client.post(
        "/auth/token",
        json={"email": settings.demo_user, "password": settings.demo_password},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    client.headers.update({"Authorization": f"Bearer {token}"})
    return client
