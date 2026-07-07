"""Agentic clinical assistant — PHASE 4.

Ties Phases 1–3 into a single Q&A surface via tool-use. The default is a transparent, deterministic
**tool router** (CPU): it classifies intent and calls the right tool (report summary, reasoning,
longitudinal trends, knowledge-base RAG, reference ranges), recording a `tool_trace`. A MedGemma
function-calling agent is the wired upgrade (opt-in) behind the same interface.

Safety: the assistant only surfaces what the underlying tools produce; it abstains when the tools
have nothing grounded to say, and every answer carries the disclaimer.
"""

from app.services.assistant.service import AssistantService

__all__ = ["AssistantService"]
