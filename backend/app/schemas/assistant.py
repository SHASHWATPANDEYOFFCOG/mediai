"""Phase 4 agentic assistant schemas.

The assistant answers a question by choosing and calling tools that wrap Phases 1–3 (report
summary, reasoning, trends, knowledge-base RAG, reference ranges). `tool_trace` makes the agent's
actions transparent — you can see exactly which tools produced the answer.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.rag import Citation


class AssistantQuery(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    report_id: str | None = None
    patient_id: str | None = None


class ToolCall(BaseModel):
    tool: str
    args: dict = Field(default_factory=dict)
    result_summary: str


class AssistantAnswer(BaseModel):
    question: str
    answer: str
    intent: str
    provider: str  # 'deterministic' | 'medgemma-vllm'
    tool_trace: list[ToolCall] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    abstained: bool = False
    notes: list[str] = Field(default_factory=list)
    generated_at: datetime
    disclaimer: str
