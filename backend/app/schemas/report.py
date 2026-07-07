from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from app.schemas.lab import LabResult, Sex


class ReportStatus(str, Enum):
    processing = "processing"
    completed = "completed"
    failed = "failed"


class PatientContext(BaseModel):
    """Age/sex used to pick age/sex-adjusted reference ranges. Either supplied on upload or
    parsed from the document; may be unknown, in which case adult defaults are used and results
    are marked lower-confidence."""

    age: float | None = Field(default=None, ge=0, le=120)
    sex: Sex = Sex.unknown
    source: str = Field(default="unspecified", description="'user' | 'document' | 'unspecified'")


class ParseMeta(BaseModel):
    parser_backend: str
    n_chars: int
    n_tables: int
    reading_order_confidence: float | None = None


class UploadResponse(BaseModel):
    report_id: str
    status: ReportStatus
    disclaimer: str


class ReportResult(BaseModel):
    report_id: str
    status: ReportStatus
    created_at: datetime

    # Phase 4: longitudinal grouping. `patient_id` links reports for the same (pseudonymous)
    # patient; `collected_date` (ISO, best-effort from the document) is the time axis for trends.
    patient_id: str | None = None
    collected_date: str | None = None

    filename: str | None = None
    patient: PatientContext
    parse_meta: ParseMeta | None = None

    results: list[LabResult] = Field(default_factory=list)
    # Convenience roll-ups for the dashboard.
    n_abnormal: int = 0
    n_critical: int = 0

    error: str | None = None
    # Mandatory on every result surface.
    disclaimer: str
