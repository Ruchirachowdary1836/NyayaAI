"""Supreme Court & High Court Precedent Authority Graph (OVERRULED / DISTINGUISHED / FOLLOWED).

Automatically flags if a user, brief, or opposing counsel cites an overruled or struck-down judgment.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class PrecedentStatus:
    case_name: str
    citation: str
    court: str
    year: int
    status: str  # "GOOD_LAW" | "OVERRULED" | "PARTIALLY_OVERRULED" | "DISTINGUISHED"
    relation: str  # "OVERRULED_BY" | "FOLLOWED_BY" | "AFFIRMED_BY" | "STRUCK_DOWN_STATUTE"
    affecting_case: str
    affecting_citation: str
    topic: str
    warning: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


PRECEDENT_AUTHORITIES: tuple[PrecedentStatus, ...] = (
    PrecedentStatus(
        case_name="ADM Jabalpur v. Shivkant Shukla",
        citation="(1976) 2 SCC 521",
        court="Supreme Court of India",
        year=1976,
        status="OVERRULED",
        relation="OVERRULED_BY",
        affecting_case="Justice K.S. Puttaswamy (Retd.) v. Union of India",
        affecting_citation="(2017) 10 SCC 1",
        topic="Article 21 / Habeas Corpus during Emergency",
        warning="CRITICAL: Expressly overruled by 9-judge bench in Puttaswamy (2017). Do NOT cite as good law.",
    ),
    PrecedentStatus(
        case_name="A.K. Gopalan v. State of Madras",
        citation="AIR 1950 SC 27",
        court="Supreme Court of India",
        year=1950,
        status="OVERRULED",
        relation="OVERRULED_BY",
        affecting_case="Maneka Gandhi v. Union of India",
        affecting_citation="(1978) 1 SCC 248",
        topic="Article 21 Procedure Established by Law",
        warning="CRITICAL: Narrow interpretation of Article 21 overruled by R.C. Cooper (1970) and Maneka Gandhi (1978).",
    ),
    PrecedentStatus(
        case_name="M.P. Sharma v. Satish Chandra",
        citation="AIR 1954 SC 300",
        court="Supreme Court of India",
        year=1954,
        status="OVERRULED",
        relation="OVERRULED_BY",
        affecting_case="Justice K.S. Puttaswamy (Retd.) v. Union of India",
        affecting_citation="(2017) 10 SCC 1",
        topic="Right to Privacy",
        warning="CRITICAL: Overruled to the extent it held privacy is not a fundamental right (Puttaswamy 2017).",
    ),
    PrecedentStatus(
        case_name="Kharak Singh v. State of Uttar Pradesh",
        citation="AIR 1963 SC 1295",
        court="Supreme Court of India",
        year=1963,
        status="OVERRULED",
        relation="OVERRULED_BY",
        affecting_case="Justice K.S. Puttaswamy (Retd.) v. Union of India",
        affecting_citation="(2017) 10 SCC 1",
        topic="Right to Privacy / Surveillance",
        warning="CRITICAL: Majority holding denying fundamental right to privacy overruled by Puttaswamy (2017).",
    ),
    PrecedentStatus(
        case_name="Suresh Kumar Koushal v. Naz Foundation",
        citation="(2014) 1 SCC 1",
        court="Supreme Court of India",
        year=2013,
        status="OVERRULED",
        relation="OVERRULED_BY",
        affecting_case="Navtej Singh Johar v. Union of India",
        affecting_citation="(2018) 10 SCC 1",
        topic="Section 377 IPC / Constitutional Morality",
        warning="CRITICAL: Expressly overruled by 5-judge Constitution Bench in Navtej Singh Johar (2018).",
    ),
    PrecedentStatus(
        case_name="Shafhi Mohammad v. State of Himachal Pradesh",
        citation="(2018) 2 SCC 801",
        court="Supreme Court of India",
        year=2018,
        status="OVERRULED",
        relation="OVERRULED_BY",
        affecting_case="Arjun Panditrao Khotkar v. Kailash Kushanrao Gorantyal",
        affecting_citation="(2020) 7 SCC 1",
        topic="Electronic Evidence Certificate (IEA 65B / BSA 63)",
        warning="CRITICAL: Expressly overruled by 3-judge bench in Arjun Panditrao (2020); Section 63(4) BSA certificate is mandatory.",
    ),
    PrecedentStatus(
        case_name="Tomaso Bruno v. State of Uttar Pradesh",
        citation="(2015) 7 SCC 178",
        court="Supreme Court of India",
        year=2015,
        status="OVERRULED",
        relation="OVERRULED_BY",
        affecting_case="Arjun Panditrao Khotkar v. Kailash Kushanrao Gorantyal",
        affecting_citation="(2020) 7 SCC 1",
        topic="Electronic Evidence / CCTV Admissibility",
        warning="WARNING: Declared per incuriam on Section 65B electronic evidence in Arjun Panditrao (2020).",
    ),
    PrecedentStatus(
        case_name="Sowmithri Vishnu v. Union of India",
        citation="1985 Supp SCC 137",
        court="Supreme Court of India",
        year=1985,
        status="OVERRULED",
        relation="OVERRULED_BY",
        affecting_case="Joseph Shine v. Union of India",
        affecting_citation="(2019) 3 SCC 39",
        topic="Adultery (IPC 497 struck down)",
        warning="CRITICAL: Overruled by Joseph Shine (2018); IPC Section 497 struck down as unconstitutional.",
    ),
    PrecedentStatus(
        case_name="Arnesh Kumar v. State of Bihar",
        citation="(2014) 8 SCC 273",
        court="Supreme Court of India",
        year=2014,
        status="GOOD_LAW",
        relation="FOLLOWED_BY",
        affecting_case="Satender Kumar Antil v. CBI",
        affecting_citation="(2022) 10 SCC 51",
        topic="Anti-Automatic Arrest & Notice of Appearance (BNSS 35)",
        warning="GOOD LAW: Repeatedly affirmed in Satender Kumar Antil (2022) and codified in BNSS Section 35(3).",
    ),
    PrecedentStatus(
        case_name="Lalita Kumari v. Government of Uttar Pradesh",
        citation="(2014) 2 SCC 1",
        court="Supreme Court of India",
        year=2014,
        status="GOOD_LAW",
        relation="FOLLOWED_BY",
        affecting_case="BNSS Section 173 Statutory Codification",
        affecting_citation="Act 46 of 2023",
        topic="Mandatory FIR Registration & Preliminary Inquiry",
        warning="GOOD LAW: Constitution Bench ruling reflected in Section 173 BNSS, 2023.",
    ),
    PrecedentStatus(
        case_name="State of Haryana v. Bhajan Lal",
        citation="1992 Supp (1) SCC 335",
        court="Supreme Court of India",
        year=1992,
        status="GOOD_LAW",
        relation="FOLLOWED_BY",
        affecting_case="Neeharika Infrastructure v. State of Maharashtra",
        affecting_citation="(2021) 19 SCC 401",
        topic="Quashing of FIR under BNSS 528 / CrPC 482",
        warning="GOOD LAW: Seven illustrative quashing categories remain binding precedent under Section 528 BNSS.",
    ),
)


def check_cited_precedents(text: str) -> dict[str, Any]:
    """Scan a brief, memo, or query for cited Indian judgments and flag any OVERRULED authority."""
    low = text.lower()
    matched: list[dict[str, Any]] = []
    overruled_alerts: list[dict[str, Any]] = []

    for p in PRECEDENT_AUTHORITIES:
        # Match by distinctive first party name (e.g., "ADM Jabalpur", "Shafhi Mohammad", "A.K. Gopalan")
        first_party = p.case_name.split(" v.")[0].strip().lower()
        key_tokens = [t for t in re.findall(r"[a-z]+", first_party) if len(t) > 3 and t not in {"state", "union", "india", "justice", "retd"}]
        hit = first_party in low or (len(key_tokens) >= 1 and all(t in low for t in key_tokens[:2]))
        if hit:
            rec = p.to_dict()
            matched.append(rec)
            if p.status in {"OVERRULED", "PARTIALLY_OVERRULED"}:
                overruled_alerts.append(rec)

    return {
        "scanned_chars": len(text),
        "matched_count": len(matched),
        "overruled_count": len(overruled_alerts),
        "has_overruled_authority": len(overruled_alerts) > 0,
        "overruled_alerts": overruled_alerts,
        "matches": matched,
    }


def list_precedent_graph() -> list[dict[str, Any]]:
    return [p.to_dict() for p in PRECEDENT_AUTHORITIES]
