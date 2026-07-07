"""Imaging orchestration: quality metrics + classify + (optional) fuse with labs.

Selects the classifier (stub CPU default / MedSigLIP GPU) and assembles an `ImageAnalysis`. When a
report is supplied, runs reasoning on it and produces a fused image+labs summary.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from app.config import Settings, get_settings
from app.core.disclaimer import IMAGING_DISCLAIMER
from app.schemas.imaging import ImageAnalysis, Modality
from app.schemas.report import ReportResult
from app.services.imaging.base import ImageClassifier
from app.services.imaging.fusion import fuse
from app.services.imaging.medsiglip import MedSigLipClassifier
from app.services.imaging.quality import analyze_quality
from app.services.imaging.stub_classifier import StubImageClassifier
from app.services.reasoning import ReasoningService


def get_classifier(settings: Settings) -> ImageClassifier:
    if settings.imaging_backend == "medsiglip":
        return MedSigLipClassifier(settings.imaging_model)
    return StubImageClassifier()  # auto/stub → CPU default


class ImagingService:
    def __init__(
        self,
        settings: Settings | None = None,
        classifier: ImageClassifier | None = None,
        reasoning: ReasoningService | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.classifier = classifier or get_classifier(self.settings)
        self._reasoning = reasoning  # lazy; only needed for fusion

    def analyze(
        self,
        data: bytes,
        filename: str | None,
        modality: Modality = Modality.unknown,
        report: ReportResult | None = None,
    ) -> ImageAnalysis:
        quality = analyze_quality(data)
        out = self.classifier.classify(data, modality)

        fusion = None
        if report is not None:
            reasoning = (self._reasoning or ReasoningService()).analyze(report)
            reasoning_summary = (
                reasoning.clinician_summary if not reasoning.abstained else "no abnormal labs."
            )
            fusion = fuse(out, report, reasoning_summary)

        return ImageAnalysis(
            image_id=uuid.uuid4().hex,
            filename=filename,
            modality=modality,
            provider=out.provider,
            model=out.model,
            abstained=out.abstained,
            abstain_reason=out.abstain_reason,
            quality=quality,
            findings=out.findings,
            saliency=out.saliency,
            fusion=fusion,
            summary=self._summary(out, quality, modality),
            generated_at=datetime.now(UTC),
            disclaimer=IMAGING_DISCLAIMER,
        )

    @staticmethod
    def _summary(out, quality, modality) -> str:
        has_dims = quality.width and quality.height
        dims = f"{quality.width}x{quality.height}" if has_dims else "unknown size"
        head = f"Received a {quality.format or 'image'} ({dims}, modality: {modality.value})."
        if out.abstained:
            return head + " No diagnostic image findings were produced (vision model not enabled)."
        top = ", ".join(f.label for f in out.findings[:3])
        return head + f" Candidate findings (decision support, not diagnosis): {top}."
