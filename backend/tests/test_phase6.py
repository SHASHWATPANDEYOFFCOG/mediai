from __future__ import annotations

from app.core.audit import AuditLog
from app.core.ratelimit import RateLimiter
from app.services.deid import deidentify
from app.services.extraction.extractor import LabExtractor
from app.services.interop import from_fhir_bundle, to_fhir_bundle, to_hl7v2_oru
from app.services.parsing.models import ParsedDocument
from app.services.pipeline import PipelineOutput, build_report_result


def _report(patient_id="p1", date="2026-07-01"):
    text = (
        "Age: 54\nSex: Male\nHemoglobin | 9.2 | g/dL | 13.5-17.5\n"
        "Potassium | 6.8 | mmol/L | 3.5-5.1\n"
    )
    doc = ParsedDocument(full_text=text, backend="test")
    results, patient = LabExtractor().extract(doc, None)
    out = PipelineOutput(
        document=doc, deid=deidentify(text), results=results, patient=patient, collected_date=date
    )
    return build_report_result("rep1", "r.txt", out, patient_id=patient_id)


# ── FHIR / HL7 ──────────────────────────────────────────────────────────────
def test_fhir_bundle_shape_and_observations():
    bundle = to_fhir_bundle(_report())
    assert bundle["resourceType"] == "Bundle"
    types = [e["resource"]["resourceType"] for e in bundle["entry"]]
    assert "DiagnosticReport" in types
    assert types.count("Observation") == 2

    obs = next(
        e["resource"] for e in bundle["entry"] if e["resource"]["resourceType"] == "Observation"
    )
    assert obs["valueQuantity"]["unit"]
    assert obs["code"]["coding"][0]["system"] == "http://loinc.org"


def test_fhir_roundtrip_preserves_values_and_flags():
    bundle = to_fhir_bundle(_report())
    parsed = from_fhir_bundle(bundle)
    by_loinc = {p["loinc"]: p for p in parsed}
    assert by_loinc["718-7"]["value"] == 9.2  # hemoglobin
    assert by_loinc["718-7"]["flag"] == "low"
    assert by_loinc["2823-3"]["flag"] == "critical_high"  # potassium


def test_hl7_oru_message():
    msg = to_hl7v2_oru(_report())
    segments = msg.split("\r")
    assert segments[0].startswith("MSH|")
    assert any(s.startswith("PID|") for s in segments)
    obx = [s for s in segments if s.startswith("OBX|")]
    assert len(obx) == 2
    assert "HH" in msg  # potassium critical-high abnormal flag


# ── Audit / rate limit ──────────────────────────────────────────────────────
def test_audit_log_is_append_only():
    log = AuditLog()
    log.record(actor="a", tenant="t1", action="x", resource="r1")
    log.record(actor="b", tenant="t2", action="y", resource="r2")
    events = log.events()
    assert len(events) == 2
    events.clear()  # mutating the returned copy must not affect the log
    assert len(log.events()) == 2
    assert len(log.events(tenant="t1")) == 1


def test_rate_limiter_blocks_after_burst():
    rl = RateLimiter(rate_per_minute=60, burst=3)
    assert rl.allow("ip") and rl.allow("ip") and rl.allow("ip")
    assert rl.allow("ip") is False  # 4th exceeds burst
    assert rl.allow("other") is True  # independent key
