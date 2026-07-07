"""The single source of truth for the mandatory safety disclaimer.

Every result surface (API responses and the UI) references this text so the "decision support,
not diagnosis" framing can never drift between layers.
"""

DISCLAIMER = (
    "MediAI provides clinical DECISION SUPPORT, not a diagnosis. Results are generated from "
    "automated parsing of the uploaded document and demonstration reference ranges, and may be "
    "incomplete or incorrect. This tool is not an FDA-cleared medical device. Do not use it for "
    "diagnosis or treatment decisions. Always consult a qualified clinician."
)

# Short form for compact UI chips / tooltips.
DISCLAIMER_SHORT = "Decision support, not diagnosis — always confirm with a clinician."

# Extra framing for Phase 2 reasoning output (automated differentials).
REASONING_DISCLAIMER = (
    DISCLAIMER
    + " The conditions below are AUTOMATED, NON-DIAGNOSTIC suggestions generated from the flagged "
    "lab values alone — without history, examination, or imaging. They may be wrong or incomplete, "
    "are not ranked by a physician, and must not be used to start, stop, or change any treatment. "
    "A qualified clinician must interpret these results."
)

# Framing for Phase 5 image analysis.
IMAGING_DISCLAIMER = (
    DISCLAIMER
    + " Medical image interpretation (X-ray, ECG, CT, MRI) requires a validated vision model and, "
    "ultimately, a qualified radiologist/clinician. On CPU-only setups MediAI computes only "
    "non-diagnostic image-quality metrics and ABSTAINS from any diagnostic finding. Even with the "
    "vision model enabled, outputs are decision support, never a diagnosis, and must be confirmed."
)

# Framing for Phase 3 RAG answers (retrieval-grounded educational Q&A).
RAG_DISCLAIMER = (
    DISCLAIMER
    + " The answer below is generated only from a small demonstration knowledge base of general "
    "medical education material (see citations), not from your specific clinical situation. It is "
    "educational, may be outdated or incomplete, and is not medical advice. When the knowledge "
    "base does not cover a question, MediAI says so rather than guessing."
)
