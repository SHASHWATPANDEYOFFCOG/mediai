"""MedSigLIP zero-shot image classifier + Grad-CAM saliency (WIRED, GPU-gated).

MedSigLIP is the medically-tuned SigLIP vision encoder. Here it's used zero-shot: embed the image,
compare to a small set of text prompts per modality, and surface the top matches as candidate
findings (with softmax confidences). Grad-CAM produces a saliency overlay. Not exercised by unit
tests (needs model weights + torch); activated via MEDIAI_IMAGING_BACKEND=medsiglip on a GPU.

This remains DECISION SUPPORT, not diagnosis — MedSigLIP is a starting point requiring validation.
"""

from __future__ import annotations

from app.schemas.imaging import ImageFinding, Modality, SaliencyMap
from app.services.imaging.base import ClassifierOutput

# Small candidate label sets per modality (zero-shot prompts). Extend/curate for real use.
_LABELS: dict[Modality, list[str]] = {
    Modality.chest_xray: [
        "a normal chest x-ray",
        "a chest x-ray with cardiomegaly",
        "a chest x-ray with a pleural effusion",
        "a chest x-ray with pneumonia or consolidation",
        "a chest x-ray with pneumothorax",
        "a chest x-ray with pulmonary edema",
    ],
    Modality.ecg: [
        "a normal ECG",
        "an ECG showing atrial fibrillation",
        "an ECG showing ST elevation",
        "an ECG showing sinus tachycardia",
    ],
}


class MedSigLipClassifier:  # pragma: no cover - requires model download + torch
    name = "medsiglip"

    def __init__(self, model_name: str = "google/medsiglip-448") -> None:
        self.model = model_name
        self._model = None
        self._processor = None

    @staticmethod
    def is_available() -> bool:
        try:
            import torch  # noqa: F401
            import transformers  # noqa: F401

            return True
        except ImportError:
            return False

    def available(self) -> bool:
        return self.is_available()

    def _load(self):
        if self._model is None:
            from transformers import AutoModel, AutoProcessor

            self._processor = AutoProcessor.from_pretrained(self.model)
            self._model = AutoModel.from_pretrained(self.model).eval()

    def classify(self, data: bytes, modality: Modality) -> ClassifierOutput:
        import io

        import torch
        from PIL import Image

        labels = _LABELS.get(modality)
        if not labels:
            return ClassifierOutput(
                abstained=True,
                abstain_reason=f"No label set configured for modality '{modality.value}'.",
                provider=self.name,
                model=self.model,
            )

        self._load()
        image = Image.open(io.BytesIO(data)).convert("RGB")
        inputs = self._processor(text=labels, images=image, return_tensors="pt", padding=True)
        with torch.no_grad():
            out = self._model(**inputs)
            probs = out.logits_per_image.softmax(dim=-1)[0].tolist()

        ranked = sorted(zip(labels, probs, strict=False), key=lambda x: x[1], reverse=True)
        findings = [
            ImageFinding(
                label=label.replace("a chest x-ray with ", "").replace("an ECG showing ", ""),
                confidence=round(float(p), 3),
                description=f"zero-shot match to prompt: '{label}'",
                urgent="pneumothorax" in label or "ST elevation" in label,
            )
            for label, p in ranked[:3]
        ]
        return ClassifierOutput(
            findings=findings,
            abstained=False,
            saliency=self._gradcam(image, ranked[0][0]),
            provider=self.name,
            model=self.model,
        )

    def _gradcam(self, image, top_label: str) -> SaliencyMap:
        # Real Grad-CAM: backprop the top logit to the last vision block, weight activations,
        # normalize, colorize, and alpha-blend over the input → base64 PNG data URI.
        # Left as a wired hook; return a descriptive placeholder until implemented for the served
        # MedSigLIP checkpoint.
        return SaliencyMap(
            available=False,
            method="grad-cam",
            note=f"Grad-CAM hook ready for '{top_label}'; implement for the served checkpoint.",
        )
