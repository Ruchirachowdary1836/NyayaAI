"""Section-aware legal document chunking preserving Act, Chapter, Section, amendment date, and jurisdiction."""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class LegalChunk:
    chunk_id: str
    doc_id: str
    act: str
    short_name: str
    chapter: str
    section: str
    title: str
    text: str
    jurisdiction: str = "Union of India"
    amendment_date: str = ""
    doc_type: str = "statute"  # "statute" | "judgment"
    year: int = 2023
    citation: str = ""
    supersedes: str = ""
    sha256: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def canonical_ref(self) -> str:
        if self.doc_type == "judgment":
            return f"{self.title} ({self.citation})" if self.citation else self.title
        if self.short_name == "Constitution":
            return f"Article {self.section} of the Constitution of India"
        return f"Section {self.section} {self.short_name}"


_SECTION_SPLIT_RE = re.compile(
    r"(?m)^(?=(?:Section|Article|Sec\.?)\s+\d+[A-Za-z]?(?:\(\d+\))?[\s.:\-]+)"
)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def chunk_legal_document(
    doc: dict[str, Any],
    max_chars: int = 1200,
    overlap_chars: int = 150,
) -> list[LegalChunk]:
    """Split a statute or judgment document into section-aware chunks.

    If the document already represents a single statutory section (has ``section``),
    preserve it intact unless it exceeds ``max_chars``, in which case split on
    paragraph boundaries while inheriting all legal metadata.
    """
    doc_id = str(doc["doc_id"])
    act = str(doc.get("act", ""))
    short_name = str(doc.get("short_name", act))
    chapter = str(doc.get("chapter", ""))
    section = str(doc.get("section", ""))
    title = str(doc.get("title", ""))
    text = str(doc.get("text", "")).strip()
    jurisdiction = str(doc.get("jurisdiction", "Union of India"))
    amendment_date = str(doc.get("amendment_date", ""))
    doc_type = str(doc.get("doc_type", "statute"))
    year = int(doc.get("year", 2023))
    citation = str(doc.get("citation", ""))
    supersedes = str(doc.get("supersedes", ""))

    if not text:
        return []

    # If raw multi-section text was passed without an explicit section field, split on section headings.
    if not section and doc_type == "statute" and _SECTION_SPLIT_RE.search(text):
        parts = [p.strip() for p in _SECTION_SPLIT_RE.split(text) if p.strip()]
        chunks: list[LegalChunk] = []
        for idx, part in enumerate(parts):
            sec_match = re.match(r"(?:Section|Article|Sec\.?)\s+(\d+[A-Za-z]?(?:\(\d+\))?)", part)
            sec_num = sec_match.group(1) if sec_match else str(idx + 1)
            sub_doc = {**doc, "section": sec_num, "text": part, "doc_id": f"{doc_id}_s{sec_num}"}
            chunks.extend(chunk_legal_document(sub_doc, max_chars=max_chars, overlap_chars=overlap_chars))
        return chunks

    if len(text) <= max_chars:
        return [
            LegalChunk(
                chunk_id=f"{doc_id}#c0",
                doc_id=doc_id,
                act=act,
                short_name=short_name,
                chapter=chapter,
                section=section,
                title=title,
                text=text,
                jurisdiction=jurisdiction,
                amendment_date=amendment_date,
                doc_type=doc_type,
                year=year,
                citation=citation,
                supersedes=supersedes,
                sha256=_sha256(text),
                metadata=dict(doc.get("metadata", {})),
            )
        ]

    # Paragraph-aware splitting with overlap
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    segments: list[str] = []
    current = ""
    for para in paragraphs:
        if len(para) > max_chars:
            if current:
                segments.append(current)
                current = ""
            start = 0
            while start < len(para):
                end = min(len(para), start + max_chars)
                segments.append(para[start:end].strip())
                if end >= len(para):
                    break
                start = max(start + 1, end - overlap_chars)
        elif len(current) + len(para) + 2 <= max_chars:
            current = f"{current}\n\n{para}".strip()
        else:
            if current:
                segments.append(current)
            tail = current[-overlap_chars:].strip() if overlap_chars and current else ""
            current = f"{tail}\n\n{para}".strip() if tail else para
    if current:
        segments.append(current)

    return [
        LegalChunk(
            chunk_id=f"{doc_id}#c{idx}",
            doc_id=doc_id,
            act=act,
            short_name=short_name,
            chapter=chapter,
            section=section,
            title=title,
            text=seg,
            jurisdiction=jurisdiction,
            amendment_date=amendment_date,
            doc_type=doc_type,
            year=year,
            citation=citation,
            supersedes=supersedes,
            sha256=_sha256(seg),
            metadata=dict(doc.get("metadata", {})),
        )
        for idx, seg in enumerate(segments)
    ]
