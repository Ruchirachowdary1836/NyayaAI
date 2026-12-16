"""Celery background tasks: corpus ingestion, embedding build, and async legal drafting."""

from __future__ import annotations

import base64
from typing import Any

from packages.agents.drafting import export_draft_docx, export_draft_pdf, render_draft_template
from packages.rag.corpus import load_builtin_chunks
from packages.rag.retriever import HybridLegalRetriever

from apps.worker.celery_app import celery_app


@celery_app.task(name="nyayaai.ingest_corpus", bind=True, max_retries=3)
def ingest_corpus_task(self, corpus_version: str = "2024.07-bns-v1") -> dict[str, Any]:
    """Run the ingestion pipeline asynchronously and return versioned stats."""
    from pipelines.ingestion.flow import run_ingestion_flow

    return run_ingestion_flow(corpus_version=corpus_version)


@celery_app.task(name="nyayaai.rebuild_embeddings", bind=True, max_retries=3)
def rebuild_embeddings_task(self) -> dict[str, Any]:
    """Rebuild local dense + BM25 hybrid retrieval index."""
    chunks = load_builtin_chunks()
    retriever = HybridLegalRetriever(chunks)
    return {
        "status": "completed",
        "chunks_indexed": len(retriever.chunks),
        "vector_shape": list(retriever._dense.vectors.shape) if retriever._dense else [0, 0],
    }


@celery_app.task(name="nyayaai.generate_draft_artifact", bind=True, max_retries=2)
def generate_draft_artifact_task(
    self, template_type: str, fields: dict[str, Any], export_format: str = "pdf"
) -> dict[str, Any]:
    """Render and export a legal draft to DOCX or PDF in the background."""
    draft = render_draft_template(template_type, fields)
    raw = (
        export_draft_docx(draft["title"], draft["content"])
        if export_format == "docx"
        else export_draft_pdf(draft["title"], draft["content"])
    )
    return {
        "title": draft["title"],
        "template_type": draft["template_type"],
        "format": export_format,
        "size_bytes": len(raw),
        "content_b64": base64.b64encode(raw).decode("ascii"),
    }
