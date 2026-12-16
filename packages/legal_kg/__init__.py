"""Legal Knowledge Graph & Indian Statutory Mapping (IPC->BNS, CrPC->BNSS, IEA->BSA)."""

from packages.legal_kg.graph import (
    ActNode,
    AmendmentNode,
    Edge,
    JudgmentNode,
    LegalKnowledgeGraph,
    SectionNode,
    get_default_kg,
)
from packages.legal_kg.mappings import (
    ALL_MAPPINGS,
    LawMapping,
    convert_law,
    list_mappings,
    search_mappings,
)

__all__ = [
    "ALL_MAPPINGS",
    "ActNode",
    "AmendmentNode",
    "Edge",
    "JudgmentNode",
    "LawMapping",
    "LegalKnowledgeGraph",
    "SectionNode",
    "convert_law",
    "get_default_kg",
    "list_mappings",
    "search_mappings",
]
