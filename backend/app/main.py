"""MediAI FastAPI application.

Modular monolith: one app, clean service boundaries (parsing / extraction / … / reasoning / rag).
GPU-bound reasoning (Phase 2+) is a separate process (vLLM), so this API stays CPU-bound and
horizontally scalable on its own.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from app import __version__
from app.api.routes import admin, assistant, auth, imaging, patients, rag, reports
from app.config import get_settings
from app.core.disclaimer import DISCLAIMER
from app.core.metrics import MetricsMiddleware, get_metrics
from app.core.middleware import SecurityHeadersMiddleware
from app.core.ratelimit import RateLimiter, RateLimitMiddleware
from app.services.extraction import get_reference_service

settings = get_settings()
logging.basicConfig(level=settings.log_level)

app = FastAPI(
    title="MediAI",
    version=__version__,
    description=(
        "Clinical Decision Support System (Phase 1). "
        "DECISION SUPPORT, NOT DIAGNOSIS — not an FDA-cleared device."
    ),
)

# Middleware runs outermost-first in reverse add order. CORS added last → outermost.
app.add_middleware(MetricsMiddleware, registry=get_metrics())
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    RateLimitMiddleware,
    limiter=RateLimiter(settings.rate_limit_per_minute, settings.rate_limit_burst),
    enabled=settings.rate_limit_enabled,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(reports.router)
app.include_router(rag.router)
app.include_router(patients.router)
app.include_router(assistant.router)
app.include_router(imaging.router)
app.include_router(admin.router)


@app.get("/metrics", response_class=PlainTextResponse, tags=["meta"])
def metrics() -> str:
    return get_metrics().render()


@app.get("/health", tags=["meta"])
def health() -> dict:
    ref = get_reference_service()
    return {
        "status": "ok",
        "version": __version__,
        "reference_ranges_version": ref.version,
        "n_analytes": len(ref.analytes),
        "phases": [1, 2, 3],
    }


@app.get("/", tags=["meta"])
def root() -> dict:
    return {
        "name": "MediAI",
        "phase": 3,
        "features": ["parse+extract+flag", "reasoning", "rag"],
        "disclaimer": DISCLAIMER,
        "docs": "/docs",
    }
