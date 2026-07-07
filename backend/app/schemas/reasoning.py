"""Phase 2 reasoning schemas — the contract for differentials.

Safety is structural here: every differential carries a calibrated `confidence` and a `likelihood`
band, every differential must list the `evidence` (specific flagged labs) that supports it, and the
whole result can be `abstained` with a reason instead of forcing a top-1 label.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from app.schemas.lab import Flag


class Likelihood(str, Enum):
    """Human-facing band derived from the numeric confidence. Never 'certain'."""

    consider = "consider"  # weakest
    possible = "possible"
    likely = "likely"
    probable = "probable"  # strongest we ever assert


class Evidence(BaseModel):
    analyte: str
    display_name: str
    value: float
    unit: str
    flag: Flag
    relation: str = "supporting"  # 'supporting' | 'contradicting'
    note: str | None = None


class Differential(BaseModel):
    condition: str
    icd10: str | None = None
    likelihood: Likelihood
    confidence: float = Field(ge=0.0, le=1.0)
    urgent: bool = False
    rationale: str
    evidence: list[Evidence] = Field(default_factory=list)
    next_steps: str | None = None


class ReasoningResult(BaseModel):
    report_id: str
    provider: str  # 'heuristic' | 'medgemma-vllm' | 'llama-cpp'
    model: str | None = None

    abstained: bool = False
    abstain_reason: str | None = None

    differentials: list[Differential] = Field(default_factory=list)
    urgent_flags: list[str] = Field(default_factory=list)

    # Dual audiences (spec requirement).
    patient_summary: str
    clinician_summary: str

    generated_at: datetime
    notes: list[str] = Field(default_factory=list)
    disclaimer: str
