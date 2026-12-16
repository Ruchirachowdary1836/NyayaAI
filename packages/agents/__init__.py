"""NyayaAI Multi-Agent LangGraph Package."""

from packages.agents.drafting import (
    SUPPORTED_TEMPLATES,
    export_draft_docx,
    export_draft_pdf,
    render_draft_template,
)
from packages.agents.graph import SPECIALIST_ROLES, NyayaAgentGraph, route_specialist
from packages.agents.llm import LLMClient, LLMResponse
from packages.agents.multilingual import (
    SUPPORTED_LANGUAGES,
    detect_language,
    get_disclaimer,
    transcribe_audio_whisper,
    translate_text,
)
from packages.agents.tools import (
    case_search,
    court_fee_estimator,
    law_converter_tool,
    limitation_period_calculator,
    statute_lookup,
)

__all__ = [
    "LLMClient",
    "LLMResponse",
    "NyayaAgentGraph",
    "SPECIALIST_ROLES",
    "SUPPORTED_LANGUAGES",
    "SUPPORTED_TEMPLATES",
    "case_search",
    "court_fee_estimator",
    "detect_language",
    "export_draft_docx",
    "export_draft_pdf",
    "get_disclaimer",
    "law_converter_tool",
    "limitation_period_calculator",
    "render_draft_template",
    "route_specialist",
    "statute_lookup",
    "transcribe_audio_whisper",
    "translate_text",
]
