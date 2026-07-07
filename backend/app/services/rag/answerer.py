"""Grounded answer generation behind one interface.

- ExtractiveAnswerer (default): builds the answer by quoting the most relevant sentence from each
  retrieved chunk with a [n] citation. Faithful by construction (nothing is generated), always
  cites, and abstains when there is no evidence. CPU, deterministic.
- VllmAnswerer: MedGemma via vLLM, instructed to answer ONLY from the retrieved context, cite [n],
  or say "insufficient evidence". A post-hoc faithfulness check scores answer support against the
  context; failures fall back to the extractive answerer at the service layer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from app.config import Settings
from app.services.rag.models import RetrievedChunk
from app.services.rag.text import tokenize

_SENT_RE = re.compile(r"(?<=[.!?])\s+")
_INSUFFICIENT = "I don't have enough evidence in the knowledge base to answer that confidently."


class RagError(Exception):
    """Raised when an answerer cannot produce an answer (e.g. model server unreachable)."""


@dataclass
class AnswerOutput:
    answer: str
    citations: list[RetrievedChunk]
    faithfulness: float
    insufficient_evidence: bool = False
    notes: list[str] = field(default_factory=list)


@runtime_checkable
class Answerer(Protocol):
    name: str

    def answer(self, question: str, retrieved: list[RetrievedChunk]) -> AnswerOutput: ...


class ExtractiveAnswerer:
    name = "extractive"

    def answer(self, question: str, retrieved: list[RetrievedChunk]) -> AnswerOutput:
        if not retrieved:
            return AnswerOutput(_INSUFFICIENT, [], 0.0, insufficient_evidence=True)

        # Quote only chunks strongly relevant relative to the best hit, so marginal matches don't
        # add off-topic sentences. Always keep at least the top chunk.
        top = retrieved[0].score
        primary = [rc for rc in retrieved if rc.score >= 0.5 * top] or retrieved[:1]

        q = set(tokenize(question))
        parts = [
            f"{_best_sentence(rc.chunk.text, q)} [{i}]" for i, rc in enumerate(primary, start=1)
        ]
        return AnswerOutput(
            answer=" ".join(parts),
            citations=list(primary),
            faithfulness=1.0,  # extractive: every sentence is verbatim from a cited chunk
            insufficient_evidence=False,
            notes=["Extractive answerer: sentences quoted directly from cited sources."],
        )


class VllmAnswerer:  # pragma: no cover - requires a running vLLM server
    name = "medgemma-vllm"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model = settings.reasoning_model
        self.url = (settings.vllm_url or "").rstrip("/")

    def answer(self, question: str, retrieved: list[RetrievedChunk]) -> AnswerOutput:
        if not retrieved:
            return AnswerOutput(_INSUFFICIENT, [], 0.0, insufficient_evidence=True)
        if not self.url:
            raise RagError("MEDIAI_VLLM_URL is not configured")
        try:
            import httpx
        except ImportError as exc:
            raise RagError("httpx is required for the vLLM answerer") from exc

        context = "\n".join(
            f"[{i}] {rc.chunk.title}: {rc.chunk.text}" for i, rc in enumerate(retrieved, start=1)
        )
        messages = [
            {
                "role": "system",
                "content": (
                    "You answer medical questions for education ONLY from the provided context. "
                    "Cite sources inline as [n]. If the context does not answer the question, "
                    "reply exactly 'insufficient evidence'. Do not use outside knowledge or "
                    "give advice."
                ),
            },
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ]
        try:
            resp = httpx.post(
                f"{self.url}/chat/completions",
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": 0.0,
                    "max_tokens": 512,
                },
                timeout=self.settings.reasoning_timeout_s,
            )
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"].strip()
        except Exception as exc:
            raise RagError(f"vLLM request failed: {exc}") from exc

        insufficient = "insufficient evidence" in text.lower()
        context_tokens = set()
        for rc in retrieved:
            context_tokens |= set(tokenize(rc.chunk.searchable))
        faith = 0.0 if insufficient else compute_faithfulness(text, context_tokens)
        return AnswerOutput(
            answer=text,
            citations=[] if insufficient else list(retrieved),
            faithfulness=faith,
            insufficient_evidence=insufficient,
            notes=[f"Generated by {self.model} via vLLM (grounded, context-only)."],
        )


def _best_sentence(text: str, q_tokens: set[str]) -> str:
    sentences = [s.strip() for s in _SENT_RE.split(text) if s.strip()]
    if not sentences:
        return text.strip()
    best, best_score = sentences[0], -1.0
    for s in sentences:
        st = set(tokenize(s))
        score = len(q_tokens & st) / (len(st) or 1)
        if score > best_score:
            best, best_score = s, score
    return best


def compute_faithfulness(answer: str, context_tokens: set[str]) -> float:
    """Fraction of answer sentences whose tokens are majority-covered by the retrieved context."""
    sentences = [s for s in _SENT_RE.split(answer) if s.strip()]
    if not sentences:
        return 0.0
    supported = 0
    for s in sentences:
        st = set(tokenize(s))
        if not st:
            continue
        if len(st & context_tokens) / len(st) >= 0.5:
            supported += 1
    return round(supported / len(sentences), 3)
