from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Sex(str, Enum):
    male = "male"
    female = "female"
    unknown = "unknown"


class Flag(str, Enum):
    """Abnormality flag. `unknown` is an explicit abstention state — we never emit a bare
    top-1 label when we cannot judge (e.g. no reference range for the patient context)."""

    normal = "normal"
    low = "low"
    high = "high"
    critical_low = "critical_low"
    critical_high = "critical_high"
    unknown = "unknown"


class ReferenceRange(BaseModel):
    """The band a value was judged against, echoed back for transparency/auditability."""

    low: float | None = None
    high: float | None = None
    critical_low: float | None = None
    critical_high: float | None = None
    unit: str
    sex: Sex = Sex.unknown
    age_min: float | None = None
    age_max: float | None = None
    source: str | None = None


class LabResult(BaseModel):
    analyte: str = Field(description="Canonical analyte key, e.g. 'hemoglobin'")
    display_name: str
    loinc: str | None = None

    # Value as reported and as normalized to the canonical unit used for the range check.
    value: float
    unit: str = Field(description="Normalized (canonical) unit")
    original_value: float | None = None
    original_unit: str | None = None

    flag: Flag
    reference_range: ReferenceRange | None = None

    # Signed distance outside the normal band in canonical units (0 when in-range / unknown).
    delta: float | None = None
    # Fractional position within [low, high]: 0=at low, 1=at high, <0 below, >1 above.
    band_position: float | None = None

    confidence: float = Field(ge=0.0, le=1.0, description="Extraction confidence [0,1]")
    source_text: str | None = Field(default=None, description="Snippet the value was read from")
    notes: list[str] = Field(default_factory=list)
