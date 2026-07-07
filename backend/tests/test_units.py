from __future__ import annotations

import math

from app.services.extraction.units import convert_to_canonical, normalize_unit


def test_normalize_unit_lowercases_and_strips_micro_and_spaces():
    assert normalize_unit("mg/dL") == "mg/dl"
    assert normalize_unit("µmol/L") == "umol/l"
    assert normalize_unit("μmol/L") == "umol/l"  # greek mu variant
    assert normalize_unit("10^3 / µL") == "10^3/ul"


def test_convert_applies_alias_multiplier():
    aliases = {"mg/dl": 1.0, "mmol/l": 18.0}
    r = convert_to_canonical("mg/dL", aliases, 5.5, "mmol/L")
    assert r.recognized is True
    assert math.isclose(r.value, 99.0)
    assert r.unit == "mg/dL"


def test_convert_recognizes_canonical_unit_directly():
    r = convert_to_canonical("mg/dL", {"mmol/l": 18.0}, 90.0, "mg/dL")
    assert r.recognized is True
    assert r.value == 90.0


def test_convert_missing_unit_is_flagged_not_trusted():
    r = convert_to_canonical("mg/dL", {"mmol/l": 18.0}, 90.0, None)
    assert r.recognized is False
    assert r.value == 90.0
    assert "assumed" in (r.note or "")


def test_convert_unknown_unit_is_flagged():
    r = convert_to_canonical("mg/dL", {"mmol/l": 18.0}, 90.0, "furlongs")
    assert r.recognized is False
    assert "unrecognized" in (r.note or "")
