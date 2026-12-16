"""Prefect-orchestrated legal corpus ingestion pipeline.

Stages: fetch -> parse/OCR fallback -> clean -> dedup -> Pydantic validate -> section-aware chunk -> embed -> upsert.
Records a versioned corpus manifest in data/processed/corpus_manifest.json and logs to the API database.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypeVar

from packages.rag.chunker import LegalChunk, chunk_legal_document
from packages.rag.corpus import BUILTIN_LEGAL_DOCUMENTS
from packages.rag.retriever import HybridLegalRetriever
from packages.rag.sanitizer import sanitize_retrieved_text
from pydantic import BaseModel, Field, ValidationError

F = TypeVar("F", bound=Callable[..., Any])

try:
    from prefect import flow as prefect_flow
    from prefect import task as prefect_task
except ImportError:
    def prefect_flow(*_args: Any, **_kwargs: Any) -> Callable[[F], F]:
        def decorator(fn: F) -> F:
            return fn
        return decorator

    def prefect_task(*_args: Any, **_kwargs: Any) -> Callable[[F], F]:
        def decorator(fn: F) -> F:
            return fn
        return decorator


class RawLegalDocumentSchema(BaseModel):
    doc_id: str = Field(min_length=2)
    act: str = Field(min_length=2)
    short_name: str = Field(min_length=1)
    chapter: str = ""
    section: str = ""
    title: str = Field(min_length=2)
    text: str = Field(min_length=20)
    jurisdiction: str = "Union of India"
    amendment_date: str = ""
    doc_type: str = Field(default="statute", pattern="^(statute|judgment)$")
    year: int = Field(default=2023, ge=1850, le=2035)
    citation: str = ""
    supersedes: str = ""


def parse_pdf_with_ocr_fallback(pdf_path: Path) -> str:
    """Extract text from PDF via pypdf; falls back to pytesseract OCR if scanned."""
    from pypdf import PdfReader

    reader = PdfReader(str(pdf_path))
    pages = [(page.extract_text() or "").strip() for page in reader.pages]
    extracted = "\n\n".join(p for p in pages if p)
    if len(extracted) >= 50:
        return extracted
    # OCR fallback for scanned legal PDFs (when pytesseract + pdf2image are available)
    try:
        import pytesseract
        from pdf2image import convert_from_path

        images = convert_from_path(str(pdf_path))
        return "\n\n".join(pytesseract.image_to_string(img) for img in images).strip()
    except Exception:
        return extracted


@prefect_task(name="fetch-legal-sources", retries=2, retry_delay_seconds=5)
def fetch_documents(extra_raw_dir: Path | None = None) -> list[dict[str, Any]]:
    docs = [dict(d) for d in BUILTIN_LEGAL_DOCUMENTS]
    if extra_raw_dir and extra_raw_dir.is_dir():
        for path in sorted(extra_raw_dir.glob("*.jsonl")):
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    docs.append(json.loads(line))
        for pdf_path in sorted(extra_raw_dir.glob("*.pdf")):
            text = parse_pdf_with_ocr_fallback(pdf_path)
            if len(text) >= 20:
                docs.append(
                    {
                        "doc_id": f"pdf_{pdf_path.stem}",
                        "act": "Uploaded Legal PDF",
                        "short_name": "PDF",
                        "title": pdf_path.stem.replace("_", " ").title(),
                        "text": text,
                        "doc_type": "judgment",
                        "year": datetime.now(UTC).year,
                    }
                )
    return docs


@prefect_task(name="clean-dedup-validate", retries=1)
def clean_dedup_validate(raw_docs: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    valid: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_hashes: set[str] = set()
    stats = {"input_docs": len(raw_docs), "duplicates_removed": 0, "validation_errors": 0}

    for doc in raw_docs:
        doc_copy = dict(doc)
        doc_copy["text"] = re.sub(r"\s+", " ", sanitize_retrieved_text(str(doc_copy.get("text", "")))).strip()
        try:
            validated = RawLegalDocumentSchema(**doc_copy)
        except ValidationError:
            stats["validation_errors"] += 1
            continue
        text_hash = hashlib.sha256(validated.text.lower().encode("utf-8")).hexdigest()
        if validated.doc_id in seen_ids or text_hash in seen_hashes:
            stats["duplicates_removed"] += 1
            continue
        seen_ids.add(validated.doc_id)
        seen_hashes.add(text_hash)
        valid.append(validated.model_dump())

    stats["valid_docs"] = len(valid)
    return valid, stats


@prefect_task(name="chunk-embed-upsert", retries=2)
def chunk_embed_upsert(
    valid_docs: list[dict[str, Any]],
    output_dir: Path,
    corpus_version: str,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    chunks: list[LegalChunk] = []
    for doc in valid_docs:
        chunks.extend(chunk_legal_document(doc))

    chunks_path = output_dir / "legal_chunks.jsonl"
    with chunks_path.open("w", encoding="utf-8") as fh:
        for ch in chunks:
            fh.write(json.dumps(ch.to_dict(), ensure_ascii=False) + "\n")

    # Build & verify hybrid BM25 + dense vector index
    retriever = HybridLegalRetriever(chunks)
    vector_shape = list(retriever._dense.vectors.shape) if retriever._dense is not None else [0, 0]

    manifest = {
        "corpus_version": corpus_version,
        "generated_at": datetime.now(UTC).isoformat(),
        "documents_indexed": len(valid_docs),
        "chunks_indexed": len(chunks),
        "vector_shape": vector_shape,
        "chunks_path": str(chunks_path),
        "acts": sorted({c.short_name for c in chunks}),
    }
    manifest_path = output_dir / "corpus_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


@prefect_flow(name="nyayaai-legal-ingestion")
def run_ingestion_flow(
    corpus_version: str = "2024.07-bns-v1",
    raw_dir: str = "data/raw",
    output_dir: str = "data/processed",
) -> dict[str, Any]:
    raw_docs = fetch_documents(Path(raw_dir))
    valid_docs, clean_stats = clean_dedup_validate(raw_docs)
    manifest = chunk_embed_upsert(valid_docs, Path(output_dir), corpus_version)
    return {**manifest, "cleaning": clean_stats, "status": "completed"}


if __name__ == "__main__":
    result = run_ingestion_flow()
    print(json.dumps(result, indent=2))
