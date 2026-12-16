"""NyayaAI RAG Engine: Section-aware chunking, hybrid retrieval, reranking, and citation verification."""

from packages.rag.cache import CacheStore
from packages.rag.chunker import LegalChunk, chunk_legal_document
from packages.rag.corpus import BUILTIN_LEGAL_DOCUMENTS, load_builtin_chunks
from packages.rag.retriever import (
    HybridLegalRetriever,
    RetrievalFilters,
    RetrievedPassage,
    get_default_retriever,
)
from packages.rag.sanitizer import (
    detect_prompt_injection,
    redact_pii,
    sanitize_retrieved_text,
    sanitize_user_input,
)
from packages.rag.verifier import (
    CitationVerifier,
    ClaimVerification,
    ExtractedCitation,
    VerificationReport,
    extract_citations,
)

__all__ = [
    "BUILTIN_LEGAL_DOCUMENTS",
    "CacheStore",
    "CitationVerifier",
    "ClaimVerification",
    "ExtractedCitation",
    "HybridLegalRetriever",
    "LegalChunk",
    "RetrievalFilters",
    "RetrievedPassage",
    "VerificationReport",
    "chunk_legal_document",
    "detect_prompt_injection",
    "extract_citations",
    "get_default_retriever",
    "load_builtin_chunks",
    "redact_pii",
    "sanitize_retrieved_text",
    "sanitize_user_input",
]
