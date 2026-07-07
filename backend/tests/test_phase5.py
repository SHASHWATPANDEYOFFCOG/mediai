from __future__ import annotations

from app.schemas.imaging import Modality
from app.services.deid import deidentify
from app.services.extraction.extractor import LabExtractor
from app.services.imaging import ImagingService
from app.services.imaging.quality import analyze_quality
from app.services.parsing.models import ParsedDocument
from app.services.pipeline import PipelineOutput, build_report_result


def fake_png(w: int, h: int) -> bytes:
    return (
        b"\x89PNG\r\n\x1a\n"
        + b"\x00\x00\x00\x0dIHDR"
        + w.to_bytes(4, "big")
        + h.to_bytes(4, "big")
        + b"\x08\x02\x00\x00\x00"
        + b"\x00\x00\x00\x00"
    )


def fake_jpeg(w: int, h: int) -> bytes:
    sof = (
        b"\xff\xc0"
        + (17).to_bytes(2, "big")
        + b"\x08"
        + h.to_bytes(2, "big")
        + w.to_bytes(2, "big")
    )
    return b"\xff\xd8" + sof + b"\x00" * 8 + b"\xff\xd9"


def test_quality_reads_png_dimensions():
    q = analyze_quality(fake_png(512, 400))
    assert q.format == "PNG"
    assert q.width == 512 and q.height == 400
    assert q.megapixels is not None


def test_quality_reads_jpeg_dimensions():
    q = analyze_quality(fake_jpeg(640, 480))
    assert q.format == "JPEG"
    assert q.width == 640 and q.height == 480


def test_quality_unknown_format_is_graceful():
    q = analyze_quality(b"not an image")
    assert q.format is None
    assert q.width is None


def test_imaging_abstains_on_cpu():
    analysis = ImagingService().analyze(fake_png(1024, 1024), "cxr.png", Modality.chest_xray)
    assert analysis.abstained is True
    assert analysis.findings == []
    assert analysis.provider == "stub"
    assert analysis.saliency.available is False
    assert analysis.quality.width == 1024
    assert "not enabled" in analysis.summary or "No diagnostic" in analysis.summary
    assert "DIAGNOSIS" in analysis.disclaimer.upper()


def test_imaging_fuses_with_report():
    text = (
        "Age: 54\nSex: Male\nHemoglobin | 9.2 | g/dL | 13.5-17.5\n"
        "Potassium | 6.8 | mmol/L | 3.5-5.1\n"
    )
    doc = ParsedDocument(full_text=text, backend="test")
    results, patient = LabExtractor().extract(doc, None)
    out = PipelineOutput(document=doc, deid=deidentify(text), results=results, patient=patient)
    report = build_report_result("rep1", "r.txt", out)

    analysis = ImagingService().analyze(
        fake_png(800, 800), "cxr.png", Modality.chest_xray, report=report
    )
    assert analysis.fusion is not None
    assert analysis.fusion.report_id == "rep1"
    assert "abstained" in analysis.fusion.joint_summary.lower()
    assert "abnormal" in analysis.fusion.lab_summary.lower()
