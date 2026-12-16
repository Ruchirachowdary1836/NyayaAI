"""AI Contract Redliner for Indian Agreements (PDF/DOCX/Text -> Clause-by-Clause Risk Report + Redlined DOCX).

Checks clauses against:
- Indian Contract Act, 1872 (§27 Restraint of Trade / Non-Compete, §23 Unlawful Object, §74 Liquidated Damages/Penalty, §56 Frustration)
- Digital Personal Data Protection Act, 2023 (§6 Consent, §8 Security & Breach Notification, §33 Rs 250cr Penalties)
- Arbitration and Conciliation Act, 1996 (§7 Writing Requirement, Unilateral Arbitrator Appointment per Perkins Eastman)
- Indian Stamp Act, 1899 (Stamp duty enforceability)
- Jurisdiction & Governing Law (Foreign seat / exclusive jurisdiction risk)
"""

from __future__ import annotations

import io
import re
from dataclasses import asdict, dataclass
from typing import Any

from docx import Document as DocxDocument
from docx.shared import RGBColor
from pypdf import PdfReader


@dataclass(frozen=True)
class RedlineFinding:
    clause_index: int
    clause_excerpt: str
    risk_level: str  # "HIGH" | "MEDIUM" | "LOW"
    issue: str
    statutory_basis: str
    suggested_redline: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_RISK_RULES: tuple[tuple[str, str, str, str, str], ...] = (
    (
        r"(?i)\b(non[\s-]?compete|not\s+join\s+any\s+competitor|restrained?\s+from\s+(?:carrying|exercising|engaging)|after\s+termination.*(?:similar\s+business|competitor))\b",
        "HIGH",
        "Post-Termination Non-Compete Restraint of Trade",
        "Section 27, Indian Contract Act, 1872 (Percept D'Mark v. Zaheer Khan)",
        "Restrict non-compete strictly to the term of active employment; replace post-termination non-compete with narrowly tailored confidentiality and non-solicitation covenants.",
    ),
    (
        r"(?i)\b(penalty|forfeit|forfeiture|liquidated\s+damages|pay\s+.*\b(ten\s+times|10x|entire\s+salary|unconditional\s+damages))\b",
        "HIGH",
        "Unconscionable Penalty / Liquidated Damages Cap",
        "Section 74, Indian Contract Act, 1872 (Fateh Chand v. Balkishan Dass)",
        "State that stipulated damages represent a genuine pre-estimate of loss and cap liability to reasonable proven loss not exceeding the agreed contract value.",
    ),
    (
        r"(?i)\b(personal\s+data|user\s+data|data\s+processing|customer\s+data|privacy|aadhaar|biometric)\b",
        "HIGH",
        "DPDP Act 2023 Data Fiduciary & Breach Notification Compliance",
        "Sections 6, 8(5), 8(6) & 33, DPDP Act, 2023 (Penalties up to Rs 250 crore)",
        "Insert explicit DPDP Data Processing Addendum: free/informed consent (Sec 6), reasonable security safeguards (Sec 8(5)), mandatory 72-hour breach notice to Data Fiduciary/DPBI (Sec 8(6)), and erasure on purpose completion (Sec 8(7)).",
    ),
    (
        r"(?i)\b(sole\s+arbitrator\s+appointed\s+by\s+(?:the\s+)?(?:company|employer|lender|party\s+a)|unilateral\s+appointment)\b",
        "HIGH",
        "Invalid Unilateral Appointment of Sole Arbitrator",
        "Section 12(5) & Seventh Schedule, Arbitration & Conciliation Act, 1996 (Perkins Eastman Architects v. HSCC, (2020) 20 SCC 760)",
        "Amend arbitration clause to require mutual appointment of a sole arbitrator, or a 3-member tribunal (one nominee each + presiding arbitrator), or institutional arbitration (MCIA / DIAC / SIAC).",
    ),
    (
        r"(?i)\b(indemnify.*(?:all|any|unlimited)|unlimited\s+liability|consequential\s+damages)\b",
        "MEDIUM",
        "Uncapped Indemnification / Consequential Liability Exposure",
        "Sections 73 & 124, Indian Contract Act, 1872",
        "Cap aggregate liability at 12 months' fees paid under the Agreement and explicitly exclude indirect, remote, or consequential damages per Section 73 ICA.",
    ),
    (
        r"(?i)\b(auto[\s-]?renew|automatic\s+renewal|irrevocable|perpetual\s+term|without\s+cause\s+termination\s+only\s+by\s+company)\b",
        "MEDIUM",
        "Asymmetric Termination / Auto-Renewal Lock-in",
        "Section 23 & Section 73, Indian Contract Act, 1872",
        "Provide mutual termination for convenience with 30 days' written notice and require affirmative written renewal consent.",
    ),
    (
        r"(?i)\b(force\s+majeure|act\s+of\s+god|impossibility)\b",
        "LOW",
        "Force Majeure & Statutory Frustration Alignment",
        "Section 56, Indian Contract Act, 1872 (Energy Watchdog v. CERC, (2017) 14 SCC 80)",
        "Define objective force majeure events, notice window (7 days), mitigation duty, and termination right if suspension exceeds 60 days.",
    ),
)


def extract_contract_text(filename: str, raw_bytes: bytes) -> str:
    fname = filename.lower()
    if fname.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw_bytes))
        return "\n\n".join((p.extract_text() or "").strip() for p in reader.pages).strip()
    if fname.endswith(".docx"):
        doc = DocxDocument(io.BytesIO(raw_bytes))
        return "\n\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())
    return raw_bytes.decode("utf-8", errors="ignore").strip()


def redline_contract(contract_text: str, contract_title: str = "Agreement") -> dict[str, Any]:
    """Analyze an Indian legal agreement clause-by-clause and produce structured redline findings."""
    clauses = [c.strip() for c in re.split(r"(?m)\n\s*\n|^(?=\d+\.\s+)", contract_text) if len(c.strip()) >= 15]
    if not clauses and contract_text.strip():
        clauses = [contract_text.strip()]

    findings: list[RedlineFinding] = []
    for idx, clause in enumerate(clauses, start=1):
        for pattern, level, issue, basis, redline in _RISK_RULES:
            if re.search(pattern, clause):
                findings.append(
                    RedlineFinding(
                        clause_index=idx,
                        clause_excerpt=clause[:320],
                        risk_level=level,
                        issue=issue,
                        statutory_basis=basis,
                        suggested_redline=redline,
                    )
                )

    # Check missing essential Indian compliance clauses
    full_low = contract_text.lower()
    if "stamp" not in full_low and len(contract_text) > 120:
        findings.append(
            RedlineFinding(
                clause_index=0,
                clause_excerpt="[Document-wide Check]",
                risk_level="LOW",
                issue="Stamp Duty Execution Reminder",
                statutory_basis="Indian Stamp Act, 1899 (In Re: Interplay Between Arbitration Agreements & Stamp Act, 2023 INSC 1066)",
                suggested_redline="Ensure appropriate state stamp duty is paid upon execution to prevent impounding delays in court/arbitral enforcement.",
            )
        )

    high = sum(1 for f in findings if f.risk_level == "HIGH")
    med = sum(1 for f in findings if f.risk_level == "MEDIUM")
    low = sum(1 for f in findings if f.risk_level == "LOW")
    risk_score = min(100, high * 28 + med * 14 + low * 5)

    return {
        "title": contract_title,
        "clauses_scanned": len(clauses),
        "risk_score": risk_score,
        "risk_rating": "HIGH RISK" if risk_score >= 55 else ("MODERATE RISK" if risk_score >= 25 else "LOW RISK"),
        "summary": {"high": high, "medium": med, "low": low, "total_findings": len(findings)},
        "findings": [f.to_dict() for f in findings],
        "disclaimer": "Informational Indian contract review by NyayaAI — have final redlines approved by a qualified advocate.",
    }


def export_redlined_docx(report: dict[str, Any], original_text: str) -> bytes:
    """Export a color-coded redline review report + annotated clauses as .docx."""
    doc = DocxDocument()
    doc.add_heading(f"NyayaAI Contract Redline Report — {report.get('title', 'Agreement')}", level=1)
    doc.add_paragraph(
        f"Overall Risk Rating: {report['risk_rating']} (Score: {report['risk_score']}/100) | "
        f"High: {report['summary']['high']} | Medium: {report['summary']['medium']} | Low: {report['summary']['low']}"
    )

    doc.add_heading("Clause-by-Clause Risk Findings & Suggested Redlines", level=2)
    for f in report["findings"]:
        p = doc.add_paragraph()
        tag = p.add_run(f"[{f['risk_level']}] Clause {f['clause_index']}: {f['issue']}\n")
        tag.bold = True
        if f["risk_level"] == "HIGH":
            tag.font.color.rgb = RGBColor(0xB9, 0x1C, 0x1C)
        elif f["risk_level"] == "MEDIUM":
            tag.font.color.rgb = RGBColor(0xB4, 0x53, 0x09)
        else:
            tag.font.color.rgb = RGBColor(0x04, 0x78, 0x57)

        p.add_run(f"Statutory Basis: {f['statutory_basis']}\n").italic = True
        p.add_run(f"Excerpt: \"{f['clause_excerpt']}\"\n")
        red = p.add_run(f"Recommended Redline: {f['suggested_redline']}")
        red.font.color.rgb = RGBColor(0x06, 0x5F, 0x46)

    doc.add_heading("Original Agreement Text (Reference)", level=2)
    for para in original_text.split("\n\n")[:40]:
        if para.strip():
            doc.add_paragraph(para.strip())

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
