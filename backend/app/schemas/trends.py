"""Phase 4 longitudinal-trend schemas.

Trend direction is expressed relative to the NORMAL BAND (moving toward the reference range =
improving; away = worsening), not just raw slope — a rising value can be good or bad depending on
the analyte, so we reason about distance-from-normal, not direction of change alone.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field

from app.schemas.lab import Flag


class TrendDirection(str, Enum):
    improving = "improving"  # moving toward the normal band
    worsening = "worsening"  # moving away from the normal band
    stable = "stable"  # little change
    normal = "normal"  # in-range throughout
    unknown = "unknown"  # not enough data / no reference


class TrendPoint(BaseModel):
    date: str  # ISO date (collected_date) or report created date
    report_id: str
    value: float
    unit: str
    flag: Flag


class AnalyteTrend(BaseModel):
    analyte: str
    display_name: str
    unit: str
    loinc: str | None = None
    points: list[TrendPoint]
    direction: TrendDirection
    latest_flag: Flag
    first_value: float
    latest_value: float
    absolute_change: float
    note: str | None = None


class TrendsResult(BaseModel):
    patient_id: str
    n_reports: int
    date_range: list[str] = Field(default_factory=list)  # [earliest, latest]
    analytes: list[AnalyteTrend] = Field(default_factory=list)
    summary: str
    disclaimer: str
