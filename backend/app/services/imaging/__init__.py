"""Multimodal image analysis — PHASE 5.

CPU default computes non-diagnostic image-quality metrics and ABSTAINS from diagnostic findings.
MedSigLIP zero-shot classification + Grad-CAM saliency are wired behind the `ImageClassifier`
interface for a GPU (MEDIAI_IMAGING_BACKEND=medsiglip). When a lab report is supplied, the image
result is fused with the lab reasoning into one joint summary.

Note: true pixel-level radiology interpretation is inherently the GPU path — on CPU MediAI is
deliberately honest that it cannot read the image. See IMAGING_DISCLAIMER.
"""

from app.services.imaging.service import ImagingService, get_classifier

__all__ = ["ImagingService", "get_classifier"]
