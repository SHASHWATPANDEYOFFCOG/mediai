"""Reasoning provider contract.

A provider turns flagged labs into differentials + dual summaries. The heuristic provider (rules)
and the MedGemma/vLLM provider both implement this, so the service and API never depend on which
one is active. That's the seam that lets a GPU model replace the CPU default with no call-site
changes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from app.schemas.lab import LabResult
from app.schemas.reasoning import Differential
from app.schemas.report import PatientContext


class ReasoningError(Exception):
    """Raised when a provider cannot produce a result (e.g. model server unreachable)."""


@dataclass
class ReasoningContext:
    report_id: str
    abnormal: list[LabResult]  # flagged (low/high/critical) results
    all_results: list[LabResult]
    patient: PatientContext


@dataclass
class ProviderOutput:
    differentials: list[Differential]
    patient_summary: str
    clinician_summary: str
    notes: list[str] = field(default_factory=list)


@runtime_checkable
class ReasoningProvider(Protocol):
    name: str
    model: str | None

    def available(self) -> bool:
        """Cheap check for whether this provider can be used right now."""
        ...

    def reason(self, ctx: ReasoningContext) -> ProviderOutput:
        """Produce differentials + summaries. Raises :class:`ReasoningError` on failure."""
        ...
