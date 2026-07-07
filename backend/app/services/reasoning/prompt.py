"""Prompt construction for the MedGemma/LLM reasoning provider.

Design choices that keep the model safe:
- The model receives ONLY the structured flagged findings we extracted (already de-identified).
- It must return strict JSON matching our schema, must abstain when evidence is thin, and must not
  invent values — evidence numbers are re-attached from our own data on the way back, so the model's
  role is to propose conditions/likelihoods/prose, not to report lab values.
"""

from __future__ import annotations

import json

from app.services.reasoning.base import ReasoningContext

SYSTEM_PROMPT = (
    "You are a cautious clinical decision-support assistant. You are NOT a diagnostician. "
    "Given structured, already-extracted and de-identified lab findings, propose a short list of "
    "candidate conditions (differentials) that the abnormal values could be consistent with. "
    "Rules you must follow:\n"
    "1. Use ONLY the findings provided. Do not invent labs, values, history, or symptoms.\n"
    "2. If findings are insufficient to suggest anything, return an empty 'differentials' list.\n"
    "3. Give each differential a calibrated confidence in [0,1]; never claim certainty.\n"
    "4. Reference supporting findings by their analyte key only.\n"
    "5. Never state a definitive diagnosis or recommend specific prescriptions/doses.\n"
    "6. Output STRICT JSON only, matching the requested schema. No prose outside JSON."
)

# The exact JSON contract we parse back.
SCHEMA_HINT = {
    "differentials": [
        {
            "condition": "string",
            "icd10": "string or null",
            "confidence": "number 0-1",
            "urgent": "boolean",
            "rationale": "string",
            "evidence_analytes": ["analyte_key", "..."],
            "next_steps": "string or null",
        }
    ],
    "patient_summary": "plain-language summary for a patient",
    "clinician_summary": "concise problem list for a clinician",
}


def build_messages(ctx: ReasoningContext) -> list[dict]:
    findings = [
        {
            "analyte": r.analyte,
            "name": r.display_name,
            "value": r.value,
            "unit": r.unit,
            "flag": r.flag.value,
            "reference": _ref(r),
        }
        for r in ctx.all_results
        if r.flag.value != "normal"
    ]
    patient = {"age": ctx.patient.age, "sex": ctx.patient.sex.value}

    user = (
        "Patient context: " + json.dumps(patient) + "\n"
        "Abnormal findings (JSON): " + json.dumps(findings) + "\n\n"
        "Return JSON with this exact shape:\n" + json.dumps(SCHEMA_HINT, indent=2)
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


def _ref(r) -> str | None:
    rr = r.reference_range
    if rr is None:
        return None
    low = "" if rr.low is None else rr.low
    high = "" if rr.high is None else rr.high
    return f"{low}-{high} {rr.unit}"
