"""Reasoning service — PHASE 2.

Turns Phase-1 structured/flagged labs into candidate conditions (differentials) with calibrated
confidence, an explicit abstention state, and dual patient/clinician summaries.

Providers behind a common interface:
  - HeuristicProvider (default, CPU) — transparent rule engine over `reasoning_rules.yaml`.
  - VllmProvider — MedGemma 1.5 4B-it via an OpenAI-compatible vLLM server (GPU; opt-in via
    MEDIAI_REASONING_BACKEND=vllm + the `gpu` compose profile).

Full literature-grounded citations for each claim arrive with the Phase-3 RAG service; Phase-2
grounding is in the structured lab evidence attached to every differential.

See MODEL_CHOICES.md → "Reasoning" for the model decision, license (HAI-DEF), and benchmarks.
"""

from __future__ import annotations

from app.services.reasoning.base import (
    ProviderOutput,
    ReasoningContext,
    ReasoningError,
    ReasoningProvider,
)
from app.services.reasoning.heuristic_provider import HeuristicProvider
from app.services.reasoning.service import ReasoningService, get_provider
from app.services.reasoning.vllm_provider import VllmProvider

__all__ = [
    "ReasoningService",
    "get_provider",
    "ReasoningProvider",
    "ReasoningContext",
    "ProviderOutput",
    "ReasoningError",
    "HeuristicProvider",
    "VllmProvider",
]
