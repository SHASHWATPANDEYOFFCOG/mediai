from __future__ import annotations

from app.schemas.assistant import AssistantQuery
from app.services.assistant import AssistantService
from app.services.deid import deidentify
from app.services.extraction.extractor import LabExtractor
from app.services.parsing.models import ParsedDocument
from app.services.pipeline import PipelineOutput, build_report_result
from app.services.trends import TrendsService


def _report(text, rid, patient_id, date):
    doc = ParsedDocument(full_text=text, backend="test")
    results, patient = LabExtractor().extract(doc, None)
    out = PipelineOutput(
        document=doc, deid=deidentify(text), results=results, patient=patient, collected_date=date
    )
    return build_report_result(rid, "r.txt", out, patient_id=patient_id)


HGB_HIGH = (
    "Age: 54\nSex: Male\nHemoglobin | 11.0 | g/dL | 13.5-17.5\nPotassium | 6.8 | mmol/L | 3.5-5.1\n"
)
HGB_LOW = (
    "Age: 54\nSex: Male\nHemoglobin | 9.0 | g/dL | 13.5-17.5\nPotassium | 4.5 | mmol/L | 3.5-5.1\n"
)


def test_collected_date_extraction():
    from app.services.extraction.extractor import extract_collected_date

    assert extract_collected_date("Collected: 07/01/2026") == "2026-07-01"
    assert extract_collected_date("Specimen date: 2026-03-15") == "2026-03-15"
    assert extract_collected_date("no date here") is None


def test_trend_direction_relative_to_band():
    r1 = _report(HGB_HIGH, "a", "p1", "2026-01-10")
    r2 = _report(HGB_LOW, "b", "p1", "2026-03-10")
    result = TrendsService().compute("p1", [r1, r2])
    by = {a.analyte: a for a in result.analytes}
    # Hemoglobin fell further below range → worsening.
    assert by["hemoglobin"].direction.value == "worsening"
    # Potassium fell from critically high back into range → improving.
    assert by["potassium"].direction.value == "improving"


def test_trends_sorts_by_date_regardless_of_input_order():
    r_new = _report(HGB_LOW, "b", "p1", "2026-03-10")
    r_old = _report(HGB_HIGH, "a", "p1", "2026-01-10")
    result = TrendsService().compute("p1", [r_new, r_old])
    hgb = next(a for a in result.analytes if a.analyte == "hemoglobin")
    assert hgb.first_value == 11.0  # oldest first
    assert hgb.latest_value == 9.0


def test_assistant_intent_classification():
    a = AssistantService()
    assert a.classify("What is the trend over time?") == "trend"
    assert a.classify("What is the normal range for sodium?") == "reference"
    assert a.classify("Why is my hemoglobin low?") == "reasoning"
    assert a.classify("Summarize my abnormal results") == "summary"
    assert a.classify("What is anemia?") == "education"


def test_assistant_summary_uses_report_and_reasoning():
    report = _report(HGB_LOW, "b", "p1", "2026-03-10")
    ans = AssistantService().ask(
        AssistantQuery(question="What do my abnormal results mean?", report_id="b"), report=report
    )
    assert ans.intent == "summary"
    assert "report_summary" in [t.tool for t in ans.tool_trace]
    assert "Anemia" in ans.answer or "anemia" in ans.answer.lower()


def test_assistant_education_is_grounded_with_citations():
    ans = AssistantService().ask(AssistantQuery(question="What does anemia mean?"))
    assert ans.intent == "education"
    assert ans.citations
    assert not ans.abstained


def test_assistant_trend_without_history_notes_it():
    ans = AssistantService().ask(
        AssistantQuery(question="What is the trend over time?", patient_id="none")
    )
    assert ans.intent == "trend"
    assert ans.abstained is True
