"""Application settings, loaded from environment (prefix ``MEDIAI_``) / ``.env``.

Centralizing config here keeps secrets out of code and makes the CPU-only vs. full-stack
trade-off a matter of environment, not code branches.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo paths (…/backend/app/config.py → APP_DIR=…/backend/app)
APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"
REFERENCE_RANGES_PATH = DATA_DIR / "reference_ranges.yaml"
REASONING_RULES_PATH = DATA_DIR / "reasoning_rules.yaml"
KNOWLEDGE_CORPUS_PATH = DATA_DIR / "knowledge" / "corpus.jsonl"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MEDIAI_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    env: str = "development"
    log_level: str = "INFO"
    # Allow both localhost and 127.0.0.1 dev origins (browsers may use either).
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Auth (STUB — replace with a real IdP before any real use)
    jwt_secret: str = "CHANGE_ME_dev_only_do_not_use_in_prod"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_minutes: int = 1440
    demo_user: str = "clinician@example.com"
    demo_password: str = "demo-password"
    demo_role: str = "clinician"
    demo_tenant: str = "demo-tenant"

    # Compliance / platform (Phase 6)
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 240
    rate_limit_burst: int = 60
    security_headers_enabled: bool = True

    # Storage (optional — in-memory store used when unset)
    database_url: str | None = None
    redis_url: str | None = None
    qdrant_url: str | None = None

    # Parsing
    parser_backend: str = "auto"  # auto | docling | fallback
    max_upload_mb: int = 25

    # Reasoning (Phase 2)
    # backend: auto | heuristic | vllm | llamacpp
    #   auto     → heuristic on CPU; set to 'vllm' to use MedGemma via the gpu compose profile.
    reasoning_backend: str = "auto"
    reasoning_model: str = "google/medgemma-1.5-4b-it"
    vllm_url: str | None = None
    # Confidence calibration temperature (>1 softens, <1 sharpens). Fit offline; 1.0 = identity.
    reasoning_temperature: float = 1.0
    reasoning_timeout_s: float = 60.0

    # RAG (Phase 3)
    #   embedder:  auto | hashing | medcpt      (hashing = CPU default, zero-download)
    #   generator: auto | extractive | vllm     (extractive = CPU default, always cites)
    #   store:     memory | qdrant
    rag_embedder: str = "auto"
    rag_generator: str = "auto"
    rag_store: str = "memory"
    rag_top_k: int = 4  # chunks returned to the answerer
    rag_candidates: int = 12  # candidates pulled from each retriever before fusion/rerank
    rag_rrf_k: int = 60  # reciprocal-rank-fusion constant
    rag_min_score: float = 0.05  # evidence-filter threshold applied during retrieval
    rag_min_answer_score: float = 0.3  # below this top relevance → abstain instead of answer
    rag_rerank: bool = True

    # Assistant (Phase 4): auto | deterministic | vllm  (auto → deterministic tool-router on CPU)
    assistant_backend: str = "auto"

    # Imaging (Phase 5): auto | stub | medsiglip  (auto/stub → quality metrics + abstain on CPU)
    imaging_backend: str = "auto"
    imaging_model: str = "google/medsiglip-448"
    max_image_mb: int = 20

    @property
    def max_image_bytes(self) -> int:
        return self.max_image_mb * 1024 * 1024

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
