"""Retrieval-Augmented Generation service — PHASE 3.

MedRAG-style hybrid retrieval + grounded, cited answers:
  - Sparse: BM25 (pure Python).
  - Dense: hashing embedder (CPU default, zero-download) or MedCPT (`ncbi/MedCPT`, GPU-optional).
  - Fusion: Reciprocal Rank Fusion (k=60).
  - Rerank: lexical (default) or a cross-encoder (optional).
  - Answer: extractive-with-citations (CPU default, faithful by construction) or MedGemma via vLLM.

Safety contract: the answer is built ONLY from retrieved context; if nothing relevant is retrieved
the service returns `insufficient_evidence` instead of guessing. Every answer carries citations
(chunk id, title, source, snapshot date, url) and a faithfulness score.

See MODEL_CHOICES.md → "Retrieval" for decisions/benchmarks (MedCPT, MIRAGE).
"""

from __future__ import annotations

from app.services.rag.models import Chunk, RetrievedChunk
from app.services.rag.service import RagService, get_rag_service

__all__ = ["RagService", "get_rag_service", "Chunk", "RetrievedChunk"]
