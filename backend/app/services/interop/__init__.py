"""Healthcare interoperability — PHASE 6.

Export a MediAI `ReportResult` as a **FHIR R4** Bundle (DiagnosticReport + Observations) or an
**HL7 v2 ORU^R01** message, and parse a FHIR Bundle back to lab observations. This is how MediAI
would exchange results with an EHR. Pure functions over standard formats — no external deps.
"""

from app.services.interop.fhir import from_fhir_bundle, to_fhir_bundle
from app.services.interop.hl7 import to_hl7v2_oru

__all__ = ["to_fhir_bundle", "from_fhir_bundle", "to_hl7v2_oru"]
