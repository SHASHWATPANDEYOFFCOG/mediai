"""Phase 5 multimodal-imaging schemas.

Safety is structural: `abstained` defaults true on CPU, findings carry confidence, and diagnostic
findings only appear when a validated vision model produced them. Quality metrics are non-diagnostic
and always computed.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class Modality(str, Enum):
    chest_xray = "chest_xray"
    ecg = "ecg"
    ct = "ct"
    mri = "mri"
    other = "other"
    unknown = "unknown"


class ImageQuality(BaseModel):
    """Non-diagnostic technical metrics — computed on CPU without any medical model."""

    format: str | None = None
    width: int | None = None
    height: int | None = None
    megapixels: float | None = None
    mode: str | None = None
    mean_brightness: float | None = None  # 0–255
    contrast: float | None = None  # stddev of intensity
    sharpness: float | None = None  # edge-energy proxy
    is_grayscale: bool | None = None
    notes: list[str] = Field(default_factory=list)


class ImageFinding(BaseModel):
    label: str
    confidence: float = Field(ge=0.0, le=1.0)
    description: str | None = None
    urgent: bool = False


class SaliencyMap(BaseModel):
    available: bool = False
    method: str = "none"  # 'grad-cam' | 'intensity' | 'none'
    image_data_uri: str | None = None  # inline PNG overlay when available
    note: str | None = None


class Fusion(BaseModel):
    """Joint image + labs summary (Phase 5 goal: fuse modalities)."""

    report_id: str
    lab_summary: str
    joint_summary: str


class ImageAnalysis(BaseModel):
    image_id: str
    filename: str | None = None
    modality: Modality = Modality.unknown

    provider: str  # 'stub' | 'medsiglip'
    model: str | None = None
    abstained: bool = True
    abstain_reason: str | None = None

    quality: ImageQuality
    findings: list[ImageFinding] = Field(default_factory=list)
    saliency: SaliencyMap = Field(default_factory=SaliencyMap)
    fusion: Fusion | None = None

    summary: str
    notes: list[str] = Field(default_factory=list)
    generated_at: datetime
    disclaimer: str
