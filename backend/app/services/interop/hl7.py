"""HL7 v2.5 ORU^R01 (unsolicited observation result) message builder.

Produces the classic pipe-delimited lab-result message an LIS/EHR would ingest: MSH, PID, OBR, and
one OBX per lab value with the abnormal flag. Minimal but well-formed; a production interface adds
proper facility/app identifiers, encoding of special characters, and MLLP framing.
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.schemas.lab import Flag
from app.schemas.report import ReportResult

_FLAG_TO_ABNORMAL = {
    Flag.low: "L",
    Flag.high: "H",
    Flag.critical_low: "LL",
    Flag.critical_high: "HH",
    Flag.normal: "N",
}


def to_hl7v2_oru(report: ReportResult) -> str:
    now = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    coll = (report.collected_date or "").replace("-", "") or now[:8]
    pid = report.patient_id or "UNKNOWN"
    ctrl = report.report_id[:12]

    segments = [
        f"MSH|^~\\&|MEDIAI|MEDIAI|EHR|FAC|{now}||ORU^R01^ORU_R01|{ctrl}|P|2.5",
        f"PID|1||{pid}^^^MEDIAI^MR||DOE^SYNTHETIC||||{_sex(report)}",
        f"OBR|1||{ctrl}|11502-2^Laboratory report^LN|||{coll}",
    ]
    for i, lab in enumerate(report.results, start=1):
        rr = lab.reference_range
        ref = ""
        if rr and rr.low is not None and rr.high is not None:
            ref = f"{rr.low}-{rr.high}"
        elif rr and rr.high is not None:
            ref = f"<{rr.high}"
        elif rr and rr.low is not None:
            ref = f">{rr.low}"
        abn = _FLAG_TO_ABNORMAL.get(lab.flag, "")
        loinc = lab.loinc or ""
        segments.append(
            f"OBX|{i}|NM|{loinc}^{lab.display_name}^LN||{lab.value}|{lab.unit}|{ref}|{abn}|||F"
        )
    return "\r".join(segments)


def _sex(report: ReportResult) -> str:
    s = report.patient.sex.value
    return {"male": "M", "female": "F"}.get(s, "U")
