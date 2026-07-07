"""CPU default image classifier: ABSTAINS from diagnosis.

This is the honest behavior without a validated vision model — it returns no diagnostic findings
and says so, rather than fabricating labels. Quality metrics (computed elsewhere) are the only
image-derived output on CPU.
"""

from __future__ import annotations

from app.schemas.imaging import Modality, SaliencyMap
from app.services.imaging.base import ClassifierOutput


class StubImageClassifier:
    name = "stub"
    model: str | None = None

    def available(self) -> bool:
        return True

    def classify(self, data: bytes, modality: Modality) -> ClassifierOutput:
        return ClassifierOutput(
            findings=[],
            abstained=True,
            abstain_reason=(
                "No validated vision model is available on this deployment (CPU). Diagnostic image "
                "findings are intentionally withheld — enable MedSigLIP on a GPU "
                "(MEDIAI_IMAGING_BACKEND=medsiglip)."
            ),
            saliency=SaliencyMap(
                available=False,
                method="none",
                note="Grad-CAM saliency requires the GPU vision model.",
            ),
            provider="stub",
            model=None,
        )
