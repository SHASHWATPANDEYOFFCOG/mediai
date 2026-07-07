"""Explainability service — PHASE 3+ (stub).

In Phase 1, explainability is already concrete and non-ML: every lab result carries its reference
range, a signed delta, a band position, an extraction confidence, the source snippet it was read
from, and human-readable notes (unit/age/sex assumptions). The dashboard renders each value
against its normal band.

Later phases add: citation rendering for RAG-grounded claims, and (Phase 5) Grad-CAM saliency for
image findings. This module will host that logic behind a stable interface.
"""

from __future__ import annotations
