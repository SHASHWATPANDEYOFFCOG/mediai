"""Phase 3 RAG schemas — the contract for grounded, cited answers.

Every answer either cites the retrieved chunks it was built from, or explicitly reports
`insufficient_evidence`. `faithfulness` quantifies how much of the answer is supported by the
retrieved context (1.0 for the extractive answerer by construction).
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class RagQuery(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    # Optional: ground a follow-up question in a specific report's flagged findings.
    report_id: str | None = None


class Citation(BaseModel):
    chunk_id: str
    title: str
    source: str
    source_type: str
    date: str  # corpus snapshot date for this chunk
    section: str | None = None
    url: str | None = None
    snippet: str
    score: float  # rerank/relevance score in [0,1]-ish


class RagAnswer(BaseModel):
    question: str
    answer: str
    abstained: bool = False
    insufficient_evidence: bool = False

    citations: list[Citation] = Field(default_factory=list)
    faithfulness: float = Field(ge=0.0, le=1.0, default=0.0)

    # Provenance of the pipeline that produced this answer.
    retriever: str = "hybrid-rrf"
    embedder: str = "hashing"
    generator: str = "extractive"

    query_terms: list[str] = Field(default_factory=list)
    generated_at: datetime
    notes: list[str] = Field(default_factory=list)
    disclaimer: str


class RagStatus(BaseModel):
    corpus_version: str
    n_chunks: int
    embedder: str
    generator: str
    store: str
    rerank: bool
