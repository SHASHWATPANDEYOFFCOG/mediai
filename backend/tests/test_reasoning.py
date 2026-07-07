from __future__ import annotations

from app.services.deid import deidentify
from app.services.extraction.extractor import LabExtractor
from app.services.parsing.models import ParsedDocument
from app.services.pipeline import PipelineOutput, build_report_result
from app.services.reasoning import HeuristicProvider, ReasoningService
from app.services.reasoning.calibration import Calibrator, apply_temperature
from app.services.reasoning.service import get_provider


def _build_report(text: str, patient=None, rid: str = "r1"):
    doc = ParsedDocument(full_text=text, backend="test")
    results, resolved = LabExtractor().extract(doc, patient)
    out = PipelineOutput(document=doc, deid=deidentify(text), results=results, patient=resolved)
    return build_report_result(rid, "sample.txt", out)


def test_reasoning_on_sample_produces_expected_conditions(sample_text):
    report = _build_report(sample_text)
    result = ReasoningService(provider=HeuristicProvider()).analyze(report)

    assert result.abstained is False
    assert result.provider == "heuristic"
    conditions = " ".join(d.condition.lower() for d in result.differentials)
    for expected in ["hyperkalemia", "anemia", "dyslipidemia", "hypothyroidism"]:
        assert expected in conditions
    # Hyperglycemia present (either wording).
    assert "hyperglycemia" in conditions or "diabetes" in conditions


def test_every_differential_is_grounded_in_evidence(sample_text):
    report = _build_report(sample_text)
    result = ReasoningService(provider=HeuristicProvider()).analyze(report)
    assert result.differentials
    for d in result.differentials:
        assert 0.0 <= d.confidence <= 1.0
        assert d.evidence, f"{d.condition} has no evidence"
        assert d.rationale


def test_critical_potassium_is_urgent(sample_text):
    report = _build_report(sample_text)
    result = ReasoningService(provider=HeuristicProvider()).analyze(report)
    hyperk = next(d for d in result.differentials if "hyperkalemia" in d.condition.lower())
    assert hyperk.urgent is True
    assert any("potassium" in f.lower() for f in result.urgent_flags)
    # Urgent items sort to the top.
    assert result.differentials[0].urgent is True


def test_dual_summaries_present(sample_text):
    report = _build_report(sample_text)
    result = ReasoningService(provider=HeuristicProvider()).analyze(report)
    assert len(result.patient_summary) > 0
    assert len(result.clinician_summary) > 0
    assert result.patient_summary != result.clinician_summary
    assert "DIAGNOSIS" in result.disclaimer.upper()


def test_abstains_when_all_values_normal():
    text = "Age: 40\nSex: Male\nCreatinine | 1.0 | mg/dL | 0.74-1.35\n"
    report = _build_report(text)
    result = ReasoningService(provider=HeuristicProvider()).analyze(report)
    assert result.abstained is True
    assert result.differentials == []
    assert "within their reference ranges" in (result.abstain_reason or "")


def test_abstains_when_no_values_extracted():
    report = _build_report("This document has no lab values at all.\n")
    result = ReasoningService(provider=HeuristicProvider()).analyze(report)
    assert result.abstained is True
    assert "No lab values" in (result.abstain_reason or "")


def test_calibration_temperature_softens_confidence(sample_text):
    report = _build_report(sample_text)
    hot = ReasoningService(provider=HeuristicProvider(), calibrator=Calibrator(3.0)).analyze(report)
    base = ReasoningService(provider=HeuristicProvider(), calibrator=Calibrator(1.0)).analyze(
        report
    )
    hot_by = {d.condition: d.confidence for d in hot.differentials}
    for d in base.differentials:
        if d.confidence > 0.5:  # T>1 pulls high confidences toward 0.5
            assert hot_by[d.condition] < d.confidence


def test_apply_temperature_identity():
    assert apply_temperature(0.8, 1.0) == 0.8


def test_get_provider_auto_is_heuristic_on_cpu():
    from app.config import get_settings

    provider = get_provider(get_settings())
    assert provider.name == "heuristic"


def test_vllm_provider_failure_falls_back_to_heuristic(sample_text):
    from app.config import Settings
    from app.services.reasoning.vllm_provider import VllmProvider

    # Unreachable server → ReasoningError → service falls back to heuristic with a note.
    settings = Settings(vllm_url="http://127.0.0.1:1/v1", reasoning_backend="vllm")
    report = _build_report(sample_text)
    result = ReasoningService(provider=VllmProvider(settings)).analyze(report)
    assert result.provider == "heuristic"
    assert any("fallback" in n.lower() for n in result.notes)
    assert result.differentials  # still produced a useful result
