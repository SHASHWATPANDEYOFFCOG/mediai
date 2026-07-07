"""Heuristic (rule-based) reasoning provider — the CPU default.

No ML model: runs the transparent `RuleEngine` and composes dual patient/clinician summaries. This
always works (no GPU, no network) and doubles as the safe fallback when the MedGemma provider is
unavailable, and as the baseline the model provider should beat.
"""

from __future__ import annotations

from app.schemas.reasoning import Differential
from app.services.reasoning.base import ProviderOutput, ReasoningContext
from app.services.reasoning.rules import Rule, RuleEngine, get_rule_engine


class HeuristicProvider:
    name = "heuristic"
    model: str | None = None

    def __init__(self, engine: RuleEngine | None = None) -> None:
        self.engine = engine or get_rule_engine()

    def available(self) -> bool:
        return True

    def reason(self, ctx: ReasoningContext) -> ProviderOutput:
        differentials = self.engine.evaluate(ctx.all_results)
        by_condition = {r.condition: r for r in self.engine.rules}
        return ProviderOutput(
            differentials=differentials,
            patient_summary=self._patient_summary(ctx, differentials, by_condition),
            clinician_summary=self._clinician_summary(ctx, differentials, by_condition),
            notes=["Heuristic rule-based reasoner (no ML model): transparent, auditable baseline."],
        )

    def _patient_summary(
        self, ctx: ReasoningContext, diffs: list[Differential], by_cond: dict[str, Rule]
    ) -> str:
        n_abn = len(ctx.abnormal)
        if not diffs:
            return (
                f"MediAI found {n_abn} value(s) outside the normal range but could not match them "
                "to a known pattern. Please review the flagged values with a clinician."
            )
        lines: list[str] = []
        if any(d.urgent for d in diffs):
            lines.append("⚠ Some results may need prompt medical attention — please don't wait.")
        lines.append(
            f"MediAI found {n_abn} value(s) outside the normal range and {len(diffs)} pattern(s) "
            "that may be worth discussing with a clinician:"
        )
        for d in diffs:
            rule = by_cond.get(d.condition)
            lines.append(f"• {rule.patient if rule and rule.patient else d.condition}")
        lines.append("These are possibilities to explore — not diagnoses.")
        return "\n".join(lines)

    def _clinician_summary(
        self, ctx: ReasoningContext, diffs: list[Differential], by_cond: dict[str, Rule]
    ) -> str:
        if not diffs:
            return f"{len(ctx.abnormal)} abnormal value(s); no rule matched. Manual review advised."
        lines = [f"Problem list from flagged labs ({len(ctx.abnormal)} abnormal):"]
        for i, d in enumerate(diffs, 1):
            rule = by_cond.get(d.condition)
            icd = f" [{d.icd10}]" if d.icd10 else ""
            urgent = " (URGENT)" if d.urgent else ""
            clinician = rule.clinician if rule and rule.clinician else ""
            lines.append(
                f"{i}. {d.condition}{icd} — {d.likelihood.value}, conf {d.confidence:.2f}{urgent}. "
                f"{clinician}"
            )
        return "\n".join(lines)
