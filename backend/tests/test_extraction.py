from __future__ import annotations

from app.schemas.lab import Flag, Sex
from app.services.extraction.extractor import LabExtractor
from app.services.parsing.models import ParsedDocument


def _extract(sample_text, patient=None):
    doc = ParsedDocument(full_text=sample_text, backend="test")
    return LabExtractor().extract(doc, patient)


def test_extracts_expected_analytes_and_patient_context(sample_text):
    results, patient = _extract(sample_text)
    # Patient age/sex read from the document header.
    assert patient.age == 54
    assert patient.sex == Sex.male
    assert patient.source == "document"

    by_key = {r.analyte: r for r in results}
    # All 15 rows in the sample should be recognized.
    expected = {
        "hemoglobin",
        "hematocrit",
        "wbc",
        "platelets",
        "glucose_fasting",
        "hba1c",
        "creatinine",
        "sodium",
        "potassium",
        "alt",
        "total_cholesterol",
        "ldl",
        "hdl",
        "tsh",
        "vitamin_d",
    }
    assert expected <= set(by_key)


def test_flags_are_correct(sample_text):
    results, _ = _extract(sample_text)
    by_key = {r.analyte: r for r in results}

    assert by_key["hemoglobin"].flag == Flag.low
    assert by_key["wbc"].flag == Flag.high
    assert by_key["platelets"].flag == Flag.low
    assert by_key["glucose_fasting"].flag == Flag.high
    assert by_key["hba1c"].flag == Flag.high
    assert by_key["creatinine"].flag == Flag.normal
    assert by_key["sodium"].flag == Flag.low
    assert by_key["potassium"].flag == Flag.critical_high
    assert by_key["alt"].flag == Flag.high
    assert by_key["total_cholesterol"].flag == Flag.high
    assert by_key["ldl"].flag == Flag.high
    assert by_key["hdl"].flag == Flag.low
    assert by_key["tsh"].flag == Flag.high
    assert by_key["vitamin_d"].flag == Flag.low


def test_units_normalized_and_loinc_present(sample_text):
    results, _ = _extract(sample_text)
    hgb = next(r for r in results if r.analyte == "hemoglobin")
    assert hgb.unit == "g/dL"
    assert hgb.loinc == "718-7"
    assert hgb.original_value == 9.2
    assert hgb.confidence > 0.8  # exact match + recognized unit + table


def test_extractor_normalizes_foreign_units():
    # Hemoglobin reported in g/L should be converted to g/dL before flagging.
    text = "Age: 40\nSex: Female\nHemoglobin | 92 | g/L | 120-155\n"
    results, _ = _extract(text)
    hgb = next(r for r in results if r.analyte == "hemoglobin")
    assert abs(hgb.value - 9.2) < 1e-6
    assert hgb.unit == "g/dL"
    assert hgb.flag == Flag.low  # 9.2 < female low 12.0


def test_user_patient_context_overrides_document():
    from app.schemas.report import PatientContext

    text = "Age: 8\nSex: Female\nHemoglobin | 13.0 | g/dL | 11-15\n"
    # Force adult male context; should pick the adult male band (13.5–17.5) → low.
    results, patient = _extract(text, PatientContext(age=45, sex=Sex.male, source="user"))
    assert patient.age == 45
    assert patient.sex == Sex.male
    hgb = next(r for r in results if r.analyte == "hemoglobin")
    assert hgb.flag == Flag.low


def test_free_text_extraction():
    text = "Sodium: 134 mmol/L (135-145)\nPotassium 6.9 mmol/L\n"
    results, _ = _extract(text)
    by_key = {r.analyte: r for r in results}
    assert by_key["sodium"].flag == Flag.low
    assert by_key["potassium"].flag == Flag.critical_high
