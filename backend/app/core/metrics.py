"""Minimal Prometheus-style metrics (Phase 6 observability), dependency-free.

Counts HTTP requests by method + status and exposes them at /metrics in Prometheus text format,
plus process uptime. A production build swaps this for `prometheus_client` with histograms; the
scrape endpoint contract stays the same.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request


class MetricsRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests: dict[tuple[str, int], int] = defaultdict(int)
        self._started = time.time()

    def observe(self, method: str, status_code: int) -> None:
        with self._lock:
            self._requests[(method.upper(), status_code)] += 1

    def render(self) -> str:
        lines = [
            "# HELP mediai_http_requests_total Total HTTP requests.",
            "# TYPE mediai_http_requests_total counter",
        ]
        with self._lock:
            for (method, code), count in sorted(self._requests.items()):
                labels = f'method="{method}",status="{code}"'
                lines.append(f"mediai_http_requests_total{{{labels}}} {count}")
            uptime = time.time() - self._started
        lines.append("# HELP mediai_uptime_seconds Process uptime in seconds.")
        lines.append("# TYPE mediai_uptime_seconds gauge")
        lines.append(f"mediai_uptime_seconds {uptime:.1f}")
        return "\n".join(lines) + "\n"


_registry: MetricsRegistry | None = None


def get_metrics() -> MetricsRegistry:
    global _registry
    if _registry is None:
        _registry = MetricsRegistry()
    return _registry


class MetricsMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, registry: MetricsRegistry) -> None:
        super().__init__(app)
        self.registry = registry

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        self.registry.observe(request.method, response.status_code)
        return response
