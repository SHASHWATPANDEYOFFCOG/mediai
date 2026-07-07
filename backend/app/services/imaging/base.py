"""Image classifier contract. Stub (CPU) and MedSigLIP (GPU) implement it."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from app.schemas.imaging import ImageFinding, Modality, SaliencyMap


@dataclass
class ClassifierOutput:
    findings: list[ImageFinding] = field(default_factory=list)
    abstained: bool = True
    abstain_reason: str | None = None
    saliency: SaliencyMap = field(default_factory=SaliencyMap)
    provider: str = "stub"
    model: str | None = None


@runtime_checkable
class ImageClassifier(Protocol):
    name: str
    model: str | None

    def available(self) -> bool: ...

    def classify(self, data: bytes, modality: Modality) -> ClassifierOutput: ...
