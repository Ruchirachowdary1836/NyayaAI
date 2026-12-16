"""Multi-Document Case Bundle Analyzer (FIR + Chargesheet + Annexures).

Extracts:
1. Chronology / List of Dates across all uploaded documents
2. Potential Witness / Factual Contradictions (conflicting amounts, dates, or presence statements)
3. Cited Statutory Sections (with IPC->BNS auto-mapping) & Overruled Precedent Check
4. Structured Grounds for Quashing (BNSS §528 / Bhajan Lal) or Bail Application
"""

from __future__ import annotations

import re
from typing import Any

from packages.legal_kg.mappings import convert_law
from packages.legal_kg.precedents import check_cited_precedents

_DATE_RE = re.compile(
    r"\b(\d{1,2}[-/.\s](?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?|\d{1,2})[-/.\s]\d{2,4})\b",
    re.IGNORECASE,
)
_AMOUNT_RE = re.compile(r"(?i)(?:Rs\.?|INR|₹)\s*([\d,]+(?:\.\d+)?)")
_SEC_RE = re.compile(r"(?i)\b(IPC|BNS|CrPC|BNSS|IEA|BSA|IT\s*Act|NI\s*Act)\s*(?:sec\.?|section)?\s*(\d+[A-Za-z]?)\b")


def analyze_case_bundle(documents: list[dict[str, str]]) -> dict[str, Any]:
    """Analyze a bundle of case documents (each with 'name' and 'text')."""
    chronology: list[dict[str, str]] = []
    amounts_by_doc: dict[str, set[str]] = {}
    cited_sections: set[str] = set()
    bns_conversions: list[dict[str, str]] = []
    combined_text_parts: list[str] = []

    for doc in documents:
        name = doc.get("name", "Document")
        text = doc.get("text", "")
        combined_text_parts.append(text)
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.strip()) > 12]

        for s in sentences:
            for dm in _DATE_RE.finditer(s):
                chronology.append({"date": dm.group(1), "document": name, "event": s[:240]})

        found_amts = {m.group(1).replace(",", "") for m in _AMOUNT_RE.finditer(text)}
        if found_amts:
            amounts_by_doc[name] = found_amts

        for sm in _SEC_RE.finditer(text):
            act, sec = sm.group(1).upper(), sm.group(2).upper()
            cited_sections.add(f"{act} {sec}")
            if act in {"IPC", "CRPC", "IEA"}:
                conv = convert_law(act, sec)
                if conv:
                    bns_conversions.append(
                        {
                            "old": f"{act} {sec}",
                            "new": f"{conv[0].new_act} {conv[0].new_section}",
                            "subject": conv[0].subject,
                        }
                    )

    # Detect numerical / factual contradictions across documents
    contradictions: list[dict[str, str]] = []
    doc_names = list(amounts_by_doc.keys())
    for i in range(len(doc_names)):
        for j in range(i + 1, len(doc_names)):
            a, b = doc_names[i], doc_names[j]
            if amounts_by_doc[a] != amounts_by_doc[b]:
                contradictions.append(
                    {
                        "type": "Disputed Monetary Amount",
                        "documents": f"{a} vs. {b}",
                        "detail": f"{a} cites Rs. {', '.join(sorted(amounts_by_doc[a]))} whereas {b} cites Rs. {', '.join(sorted(amounts_by_doc[b]))}.",
                    }
                )

    combined = "\n".join(combined_text_parts)
    low = combined.lower()
    if ("present at the spot" in low or "eye witness" in low) and ("not present" in low or "out of station" in low or "alibi" in low):
        contradictions.append(
            {
                "type": "Witness Presence / Alibi Contradiction",
                "documents": "Cross-Document Witness Statements",
                "detail": "Bundle contains conflicting assertions regarding presence at the scene versus alibi/absence.",
            }
        )

    precedent_audit = check_cited_precedents(combined)

    # Generate structured BNSS §528 / Bhajan Lal Quashing & Bail Grounds
    quashing_grounds = [
        "Verify whether allegations taken at face value constitute all essential ingredients of the charged BNS sections (Bhajan Lal Category 1, 1992 Supp (1) SCC 335).",
        "Examine whether an essentially civil/commercial dispute has been given a cloak of criminal prosecution under BNS §318 / §316 (Section 528 BNSS inherent jurisdiction).",
    ]
    if contradictions:
        quashing_grounds.append(
            f"Highlight {len(contradictions)} material cross-document contradiction(s) in statements/amounts undermining prima facie credibility."
        )
    if "electronic" in low or "whatsapp" in low or "cctv" in low or "call detail" in low:
        quashing_grounds.append(
            "Challenge admissibility of secondary electronic evidence if not accompanied by a mandatory Section 63(4) BSA, 2023 hash certificate (Arjun Panditrao Khotkar, (2020) 7 SCC 1)."
        )

    return {
        "documents_analyzed": len(documents),
        "chronology_count": len(chronology),
        "chronology": chronology[:40],
        "contradictions": contradictions,
        "cited_sections": sorted(cited_sections),
        "bns_bnss_bsa_conversions": bns_conversions,
        "precedent_audit": precedent_audit,
        "quashing_and_bail_grounds": quashing_grounds,
    }
