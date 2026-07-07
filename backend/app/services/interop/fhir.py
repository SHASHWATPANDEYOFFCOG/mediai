"""FHIR R4 mapping for lab results.

`to_fhir_bundle` emits a collection Bundle with one Observation per lab value (LOINC-coded, with
valueQuantity, interpretation, and referenceRange) plus a DiagnosticReport that references them.
`from_fhir_bundle` reads Observations back out. Emitted JSON validates against the FHIR R4 resource
shapes for these fields; a real integration would add full profiles/terminology binding.
"""

from __future__ import annotations

import uuid

from app.schemas.lab import Flag
from app.schemas.report import ReportResult

_INTERP_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation"
_CATEGORY_SYSTEM = "http://terminology.hl7.org/CodeSystem/observation-category"
_LOINC = "http://loinc.org"
_UCUM = "http://unitsofmeasure.org"

_FLAG_TO_INTERP = {
    Flag.low: ("L", "Low"),
    Flag.high: ("H", "High"),
    Flag.critical_low: ("LL", "Critical low"),
    Flag.critical_high: ("HH", "Critical high"),
    Flag.normal: ("N", "Normal"),
}
_INTERP_TO_FLAG = {code: flag for flag, (code, _) in _FLAG_TO_INTERP.items()}


def to_fhir_bundle(report: ReportResult) -> dict:
    subject = {"reference": f"Patient/{report.patient_id}"} if report.patient_id else None
    effective = report.collected_date

    entries: list[dict] = []
    obs_refs: list[dict] = []
    for lab in report.results:
        obs_id = uuid.uuid4().hex
        full_url = f"urn:uuid:{obs_id}"
        obs = _observation(lab, subject, effective)
        entries.append({"fullUrl": full_url, "resource": obs})
        obs_refs.append({"reference": full_url, "display": lab.display_name})

    report_id = uuid.uuid4().hex
    diagnostic = {
        "resourceType": "DiagnosticReport",
        "id": report_id,
        "status": "final",
        "category": [{"coding": [{"system": _CATEGORY_SYSTEM, "code": "LAB"}]}],
        "code": {"coding": [{"system": _LOINC, "code": "11502-2", "display": "Laboratory report"}]},
        "result": obs_refs,
    }
    if subject:
        diagnostic["subject"] = subject
    if effective:
        diagnostic["effectiveDateTime"] = effective

    entries.insert(0, {"fullUrl": f"urn:uuid:{report_id}", "resource": diagnostic})
    return {
        "resourceType": "Bundle",
        "type": "collection",
        "meta": {"tag": [{"system": "https://mediai.example", "code": "decision-support"}]},
        "entry": entries,
    }


def _observation(lab, subject: dict | None, effective: str | None) -> dict:
    obs: dict = {
        "resourceType": "Observation",
        "status": "final",
        "category": [{"coding": [{"system": _CATEGORY_SYSTEM, "code": "laboratory"}]}],
        "code": {
            "coding": (
                [{"system": _LOINC, "code": lab.loinc, "display": lab.display_name}]
                if lab.loinc
                else []
            ),
            "text": lab.display_name,
        },
        "valueQuantity": {
            "value": lab.value,
            "unit": lab.unit,
            "system": _UCUM,
            "code": lab.unit,
        },
    }
    if subject:
        obs["subject"] = subject
    if effective:
        obs["effectiveDateTime"] = effective

    interp = _FLAG_TO_INTERP.get(lab.flag)
    if interp:
        obs["interpretation"] = [
            {"coding": [{"system": _INTERP_SYSTEM, "code": interp[0], "display": interp[1]}]}
        ]
    rr = lab.reference_range
    if rr and (rr.low is not None or rr.high is not None):
        band: dict = {}
        if rr.low is not None:
            band["low"] = {"value": rr.low, "unit": rr.unit, "system": _UCUM, "code": rr.unit}
        if rr.high is not None:
            band["high"] = {"value": rr.high, "unit": rr.unit, "system": _UCUM, "code": rr.unit}
        obs["referenceRange"] = [band]
    return obs


def from_fhir_bundle(bundle: dict) -> list[dict]:
    """Extract lab observations from a FHIR Bundle into simple dicts (round-trip friendly)."""
    out: list[dict] = []
    for entry in bundle.get("entry", []):
        res = entry.get("resource", {})
        if res.get("resourceType") != "Observation":
            continue
        vq = res.get("valueQuantity", {})
        interp_code = None
        for i in res.get("interpretation", []):
            for c in i.get("coding", []):
                interp_code = c.get("code")
        code = None
        for c in res.get("code", {}).get("coding", []):
            code = c.get("code")
        out.append(
            {
                "display": res.get("code", {}).get("text"),
                "loinc": code,
                "value": vq.get("value"),
                "unit": vq.get("unit"),
                "flag": _INTERP_TO_FLAG.get(interp_code, Flag.unknown).value,
            }
        )
    return out
