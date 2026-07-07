"""Reasoning orchestration: ReportResult → ReasoningResult.

Responsibilities kept out of the providers: choosing the provider, abstaining when there's nothing
to reason about, calibrating confidences, computing urgent flags, and falling back to the heuristic
provider if the model provider fails. Providers only turn findings into differentials + summaries.
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.config import Settings, get_settings
from app.core.disclaimer import REASONING_DISCLAIMER
from app.schemas.lab import Flag
from app.schemas.reasoning import ReasoningResult
from app.schemas.report import ReportResult
from app.services.reasoning.base import (
    ReasoningContext,
    ReasoningError,
    ReasoningProvider,
)
from app.services.reasoning.calibration import Calibrator
from app.services.reasoning.heuristic_provider import HeuristicProvider
from app.services.reasoning.rules import likelihood_for
from app.services.reasoning.vllm_provider import VllmProvider

_ABNORMAL = {Flag.low, Flag.high, Flag.critical_low, Flag.critical_high}
_CRITICAL = {Flag.critical_low, Flag.critical_high}


def get_provider(settings: Settings) -> ReasoningProvider:
    """Select a reasoning provider.

    'auto' resolves to the heuristic (CPU) provider — the model path is opt-in via
    MEDIAI_REASONING_BACKEND=vllm so a missing/unreachable GPU server never adds latency to the
    default path. Trade-off: explicit > magic for something that costs a network round-trip."""
    backend = settings.reasoning_backend.lower()
    if backend in ("vllm", "medgemma"):
        return VllmProvider(settings)
    if backend == "heuristic":
        return HeuristicProvider()
    # auto (and anything unknown) → heuristic
    return HeuristicProvider()


class ReasoningService:
    def __init__(
        self,
        provider: ReasoningProvider | None = None,
        settings: Settings | None = None,
        calibrator: Calibrator | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.provider = provider or get_provider(self.settings)
        self.calibrator = calibrator or Calibrator(self.settings.reasoning_temperature)

    def analyze(self, report: ReportResult) -> ReasoningResult:
        abnormal = [r for r in report.results if r.flag in _ABNORMAL]

        if not report.results:
            return self._abstain(report, "No lab values were extracted from this report.", "n/a")
        if not abnormal:
            return self._abstain(
                report,
                "All extracted values are within their reference ranges.",
                self.provider.name,
            )

        ctx = ReasoningContext(
            report_id=report.report_id,
            abnormal=abnormal,
            all_results=report.results,
            patient=report.patient,
        )

        notes: list[str] = []
        provider_name = self.provider.name
        model = self.provider.model
        try:
            out = self.provider.reason(ctx)
        except ReasoningError as exc:
            notes.append(
                f"Provider '{self.provider.name}' unavailable ({exc}); used heuristic fallback."
            )
            fallback = HeuristicProvider()
            out = fallback.reason(ctx)
            provider_name = fallback.name
            model = None

        diffs = [self._calibrate(d) for d in out.differentials]
        urgent_flags = [
            f"{r.display_name} {r.flag.value.replace('_', ' ')}"
            for r in report.results
            if r.flag in _CRITICAL
        ]

        return ReasoningResult(
            report_id=report.report_id,
            provider=provider_name,
            model=model,
            abstained=len(diffs) == 0,
            abstain_reason=(
                None if diffs else "Abnormal values present but none matched a known pattern."
            ),
            differentials=diffs,
            urgent_flags=urgent_flags,
            patient_summary=out.patient_summary,
            clinician_summary=out.clinician_summary,
            generated_at=datetime.now(UTC),
            notes=notes + out.notes,
            disclaimer=REASONING_DISCLAIMER,
        )

    def _calibrate(self, differential):
        cal = round(self.calibrator(differential.confidence), 3)
        return differential.model_copy(
            update={"confidence": cal, "likelihood": likelihood_for(cal)}
        )

    def _abstain(self, report: ReportResult, reason: str, provider: str) -> ReasoningResult:
        urgent_flags = [
            f"{r.display_name} {r.flag.value.replace('_', ' ')}"
            for r in report.results
            if r.flag in _CRITICAL
        ]
        return ReasoningResult(
            report_id=report.report_id,
            provider=provider,
            model=None,
            abstained=True,
            abstain_reason=reason,
            differentials=[],
            urgent_flags=urgent_flags,
            patient_summary=(
                "MediAI has nothing to suggest here: " + reason + " Please review with a clinician."
            ),
            clinician_summary=reason,
            generated_at=datetime.now(UTC),
            notes=[],
            disclaimer=REASONING_DISCLAIMER,
        )
