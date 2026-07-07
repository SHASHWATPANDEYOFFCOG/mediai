"""Deterministic tool-routing assistant (CPU default) + wired MedGemma agent seam.

The router classifies the question's intent and calls the matching tool over Phases 1–3, then
composes a natural-language answer and records a transparent `tool_trace`. A MedGemma
function-calling agent is the documented upgrade (`assistant_backend=vllm`) behind this same
`ask()` interface.
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.config import Settings, get_settings
from app.core.disclaimer import DISCLAIMER
from app.schemas.assistant import AssistantAnswer, AssistantQuery, ToolCall
from app.schemas.lab import Flag, Sex
from app.schemas.report import ReportResult
from app.services.extraction import get_reference_service
from app.services.rag import get_rag_service
from app.services.reasoning import ReasoningService
from app.services.trends import TrendsService

_ABNORMAL = {Flag.low, Flag.high, Flag.critical_low, Flag.critical_high}

_TREND_KW = (
    "trend",
    "over time",
    "compared",
    "since last",
    "previous",
    "getting worse",
    "getting better",
    "improv",
    "worsen",
    "progress",
    "history",
    "change over",
)
_REASON_KW = (
    "differential",
    "condition",
    "diagnos",
    "what could",
    "what might",
    "why is",
    "why are",
    "why am",
    "cause",
    "reason for",
)
_SUMMARY_KW = (
    "summary",
    "summarize",
    "overview",
    "what's wrong",
    "whats wrong",
    "abnormal",
    "out of range",
    "flagged",
    "explain my results",
    "results mean",
    "interpret",
    "what do my",
)
_REFERENCE_KW = ("normal range", "reference range", "normal level", "normal value", "what should")


class AssistantService:
    def __init__(
        self,
        reasoning: ReasoningService | None = None,
        rag=None,
        trends: TrendsService | None = None,
        reference=None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.reasoning = reasoning or ReasoningService()
        self.rag = rag or get_rag_service()
        self.trends = trends or TrendsService()
        self.reference = reference or get_reference_service()

    def classify(self, question: str) -> str:
        q = question.lower()
        if any(k in q for k in _TREND_KW):
            return "trend"
        if any(k in q for k in _REFERENCE_KW):
            return "reference"
        if any(k in q for k in _REASON_KW):
            return "reasoning"
        if any(k in q for k in _SUMMARY_KW):
            return "summary"
        return "education"

    def ask(
        self,
        query: AssistantQuery,
        report: ReportResult | None = None,
        patient_reports: list[ReportResult] | None = None,
    ) -> AssistantAnswer:
        intent = self.classify(query.question)
        trace: list[ToolCall] = []
        notes: list[str] = []
        citations = []
        abstained = False

        if intent == "trend":
            answer, abstained = self._do_trend(query, patient_reports, trace, notes)
        elif intent == "reference":
            answer, abstained = self._do_reference(query, trace)
        elif intent == "reasoning":
            answer, abstained = self._do_reasoning(report, trace, notes)
        elif intent == "summary":
            answer, abstained = self._do_summary(report, trace, notes)
        else:  # education → grounded RAG
            answer, citations, abstained = self._do_education(query, report, trace)

        return AssistantAnswer(
            question=query.question,
            answer=answer,
            intent=intent,
            provider="deterministic",
            tool_trace=trace,
            citations=citations,
            abstained=abstained,
            notes=notes,
            generated_at=datetime.now(UTC),
            disclaimer=DISCLAIMER,
        )

    # ── tools ─────────────────────────────────────────────────────────────────
    def _do_trend(self, query, patient_reports, trace, notes):
        if not query.patient_id or not patient_reports:
            notes.append("No patient history available; attach reports to a patient_id for trends.")
            return (
                "I can show trends once this patient has reports over time. Upload reports "
                "with the same patient id to build a history."
            ), True
        result = self.trends.compute(query.patient_id, patient_reports)
        trace.append(
            ToolCall(
                tool="get_trends",
                args={"patient_id": query.patient_id},
                result_summary=f"{len(result.analytes)} analytes across {result.n_reports} reports",
            )
        )
        worsening = [a for a in result.analytes if a.direction.value == "worsening"]
        lines = [result.summary]
        for a in worsening[:6]:
            lines.append(
                f"• {a.display_name}: {a.first_value}→{a.latest_value} {a.unit} (worsening)"
            )
        return "\n".join(lines), False

    def _do_reference(self, query, trace):
        match = self.reference.match_analyte(query.question)
        if not match:
            return "Tell me which lab value you'd like the reference range for.", True
        key, _ = match
        rr = self.reference.resolve(key, None, Sex.unknown)
        a = self.reference.analytes[key]
        trace.append(
            ToolCall(
                tool="reference_range",
                args={"analyte": key},
                result_summary=f"{a.display_name} range",
            )
        )
        if rr is None:
            return f"I don't have a reference range for {a.display_name}.", True
        lo = rr.low if rr.low is not None else "—"
        hi = rr.high if rr.high is not None else "—"
        return (
            f"The typical adult reference range for {a.display_name} is {lo}–{hi} "
            f"{a.canonical_unit} (varies by lab, age, and sex)."
        ), False

    def _do_reasoning(self, report, trace, notes):
        if report is None:
            notes.append("No report attached.")
            return "Attach a report and I can suggest possible considerations from the labs.", True
        result = self.reasoning.analyze(report)
        trace.append(
            ToolCall(
                tool="reasoning",
                args={"report_id": report.report_id},
                result_summary=f"{len(result.differentials)} differentials",
            )
        )
        if result.abstained:
            return f"No conditions to suggest: {result.abstain_reason}", True
        lines = ["Possible considerations from the flagged labs (not a diagnosis):"]
        for d in result.differentials[:5]:
            urgent = " — URGENT" if d.urgent else ""
            pct = int(d.confidence * 100)
            lines.append(f"• {d.condition} ({d.likelihood.value}, {pct}%){urgent}")
        return "\n".join(lines), False

    def _do_summary(self, report, trace, notes):
        if report is None:
            notes.append("No report attached.")
            return "Attach a report and I'll summarize what's in and out of range.", True
        abnormal = [r for r in report.results if r.flag in _ABNORMAL]
        trace.append(
            ToolCall(
                tool="report_summary",
                args={"report_id": report.report_id},
                result_summary=f"{len(abnormal)} abnormal of {len(report.results)}",
            )
        )
        lines = [f"This report has {len(abnormal)} abnormal value(s) out of {len(report.results)}."]
        for r in abnormal[:8]:
            flag = r.flag.value.replace("_", " ")
            lines.append(f"• {r.display_name}: {r.value} {r.unit} ({flag})")
        # Chain in reasoning for a richer answer.
        reasoning = self.reasoning.analyze(report)
        if not reasoning.abstained and reasoning.differentials:
            trace.append(
                ToolCall(
                    tool="reasoning",
                    args={"report_id": report.report_id},
                    result_summary=f"{len(reasoning.differentials)} differentials",
                )
            )
            top = ", ".join(d.condition for d in reasoning.differentials[:3])
            lines.append(f"Considerations to discuss with a clinician: {top}.")
        return "\n".join(lines), False

    def _do_education(self, query, report, trace):
        expand = []
        if report is not None:
            expand = [r.display_name for r in report.results if r.flag in _ABNORMAL]
        ans = self.rag.answer(query.question, expand)
        trace.append(
            ToolCall(
                tool="knowledge_rag",
                args={"question": query.question},
                result_summary=f"{len(ans.citations)} citations",
            )
        )
        return ans.answer, list(ans.citations), ans.abstained
