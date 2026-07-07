"""Fuse image analysis with the patient's labs (Phase 5 multimodal goal).

Combines the (abstained-or-real) image findings with the lab reasoning into one joint summary. On
CPU the image half abstains, so the joint summary leans on the labs and says the image needs the
vision model — an honest fusion, not a fabricated one.
"""

from __future__ import annotations

from app.schemas.imaging import Fusion
from app.schemas.report import ReportResult
from app.services.imaging.base import ClassifierOutput


def fuse(image_out: ClassifierOutput, report: ReportResult, reasoning_summary: str) -> Fusion:
    lab_summary = (
        f"{report.n_abnormal} abnormal lab value(s)"
        + (f", {report.n_critical} critical" if report.n_critical else "")
        + "."
    )
    if image_out.abstained:
        joint = (
            "Image analysis abstained (no validated vision model on this deployment). "
            f"From the labs: {reasoning_summary} Correlate the image clinically with a radiologist "
            "and the lab findings."
        )
    else:
        top = ", ".join(f"{f.label} ({int(f.confidence * 100)}%)" for f in image_out.findings[:3])
        joint = (
            f"Image candidate findings: {top}. From the labs: {reasoning_summary} "
            "These modalities should be interpreted together by a clinician."
        )
    return Fusion(report_id=report.report_id, lab_summary=lab_summary, joint_summary=joint)
