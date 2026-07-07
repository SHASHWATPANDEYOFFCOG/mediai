from __future__ import annotations

import math

from app.schemas.lab import Flag, Sex


def test_analyte_matching_exact_and_abbrev(reference_service):
    assert reference_service.match_analyte("Hemoglobin") == ("hemoglobin", "exact")
    assert reference_service.match_analyte("Hb") == ("hemoglobin", "exact")
    assert reference_service.match_analyte("HbA1c") == ("hba1c", "exact")
    # Parenthetical is stripped before matching.
    assert reference_service.match_analyte("Glucose (Fasting)")[0] == "glucose_fasting"
    assert reference_service.match_analyte("Vitamin D (25-OH)")[0] == "vitamin_d"
    assert reference_service.match_analyte("Total nonsense value") is None


def test_sex_specific_band_selection(reference_service):
    male = reference_service.resolve("hemoglobin", 54, Sex.male)
    female = reference_service.resolve("hemoglobin", 54, Sex.female)
    assert (male.low, male.high) == (13.5, 17.5)
    assert (female.low, female.high) == (12.0, 15.5)


def test_pediatric_band_selection_by_age(reference_service):
    child = reference_service.resolve("hemoglobin", 8, Sex.unknown)
    assert (child.low, child.high) == (11.5, 15.5)  # 'any' 5–12 band


def test_unknown_age_assumes_adult_and_lowers_confidence(reference_service):
    rr = reference_service.resolve("hemoglobin", None, Sex.male)
    assert (rr.low, rr.high) == (13.5, 17.5)
    assert rr.confidence_factor < 1.0
    assert any("age unknown" in n for n in rr.notes)


def test_unknown_sex_widens_union_conservatively(reference_service):
    rr = reference_service.resolve("hemoglobin", 30, Sex.unknown)
    # Widened union of male(13.5–17.5) and female(12.0–15.5).
    assert (rr.low, rr.high) == (12.0, 17.5)
    assert rr.confidence_factor < 1.0
    assert any("widened" in n for n in rr.notes)


def test_flag_classification(reference_service):
    assert reference_service.flag("hemoglobin", 9.2, 54, Sex.male).flag == Flag.low
    assert reference_service.flag("hemoglobin", 15.0, 54, Sex.male).flag == Flag.normal
    assert reference_service.flag("wbc", 13.5, 54, Sex.male).flag == Flag.high
    assert reference_service.flag("potassium", 6.8, 54, Sex.male).flag == Flag.critical_high
    assert reference_service.flag("sodium", 118, 54, Sex.male).flag == Flag.critical_low


def test_one_sided_ranges(reference_service):
    # Total cholesterol has only an upper bound; HDL only a lower bound.
    chol = reference_service.flag("total_cholesterol", 245, 54, Sex.male)
    assert chol.flag == Flag.high
    assert chol.band_position is None  # no lower bound → no position
    hdl = reference_service.flag("hdl", 38, 54, Sex.male)
    assert hdl.flag == Flag.low


def test_delta_and_band_position(reference_service):
    r = reference_service.flag("hemoglobin", 9.2, 54, Sex.male)
    assert math.isclose(r.delta, 9.2 - 13.5, abs_tol=1e-6)
    # 9.2 sits below the band → negative band position.
    assert r.band_position is not None and r.band_position < 0

    normal = reference_service.flag("hemoglobin", 15.5, 54, Sex.male)
    assert normal.delta == 0.0
    assert math.isclose(normal.band_position, (15.5 - 13.5) / (17.5 - 13.5), abs_tol=1e-6)


def test_unit_conversion_via_service(reference_service):
    # 92 g/L → 9.2 g/dL ; 88.42 µmol/L → ~1.0 mg/dL creatinine
    hgb = reference_service.convert("hemoglobin", 92.0, "g/L")
    assert math.isclose(hgb.value, 9.2, abs_tol=1e-6)
    creat = reference_service.convert("creatinine", 88.42, "umol/L")
    assert math.isclose(creat.value, 1.0, abs_tol=0.02)


def test_no_range_returns_unknown_flag(reference_service):
    # eGFR has only an adult (18+) band; age 5 → no band → abstain.
    r = reference_service.flag("egfr", 80, 5, Sex.unknown)
    assert r.flag == Flag.unknown
    assert r.reference is None
