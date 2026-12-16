"""Explainable Bail & Sentencing Predictor for Indian Offences (BNS 2023 / BNSS 2023 / IT Act / NI Act).

Provides statutory classification (Bailable vs Non-Bailable, Cognizable vs Non-Cognizable,
Triable Court, Maximum Punishment), Arnesh Kumar / BNSS §35(3) Notice of Appearance check,
and Satender Kumar Antil (2022) 10 SCC 51 bail category.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

from packages.legal_kg.mappings import convert_law


@dataclass(frozen=True)
class OffenceProfile:
    act: str
    section: str
    old_equivalent: str
    offence_name: str
    max_punishment: str
    max_years: int  # 99 for life/death
    cognizable: bool
    bailable: bool
    triable_by: str
    antil_category: str  # A, B, C, or D per Satender Kumar Antil (2022) 10 SCC 51
    arnesh_kumar_applies: bool  # True if max_years <= 7

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


OFFENCE_MATRIX: dict[tuple[str, str], OffenceProfile] = {
    ("BNS", "103"): OffenceProfile("BNS", "103", "IPC 302", "Murder / Mob Lynching", "Death or Imprisonment for Life + Fine", 99, True, False, "Court of Session", "Category B (Triable by Sessions / Life or Death)", False),
    ("BNS", "105"): OffenceProfile("BNS", "105", "IPC 304", "Culpable Homicide Not Amounting to Murder", "5 to 10 years or Life Imprisonment + Fine", 99, True, False, "Court of Session", "Category B", False),
    ("BNS", "106"): OffenceProfile("BNS", "106", "IPC 304A", "Causing Death by Negligence / Hit-and-Run", "Up to 5 years (Sec 106(1)); Up to 10 years hit-and-run (Sec 106(2))", 10, True, True, "Magistrate of the First Class", "Category A (106(1)) / Category B (106(2))", True),
    ("BNS", "108"): OffenceProfile("BNS", "108", "IPC 306", "Abetment of Suicide", "Up to 10 years + Fine", 10, True, False, "Court of Session", "Category B", False),
    ("BNS", "109"): OffenceProfile("BNS", "109", "IPC 307", "Attempt to Murder", "Up to 10 years (or Life if hurt caused) + Fine", 99, True, False, "Court of Session", "Category B", False),
    ("BNS", "111"): OffenceProfile("BNS", "111", "New", "Organised Crime", "5 years to Life / Death + Min Rs 5-10 Lakh Fine", 99, True, False, "Court of Session", "Category C (Special / Heinous Offence)", False),
    ("BNS", "115"): OffenceProfile("BNS", "115(2)", "IPC 323", "Voluntarily Causing Hurt", "Up to 1 year or Fine up to Rs 10,000 or both", 1, False, True, "Any Magistrate", "Category A (Bailable as of right under BNSS 478)", True),
    ("BNS", "117"): OffenceProfile("BNS", "117(2)", "IPC 325", "Voluntarily Causing Grievous Hurt", "Up to 7 years + Fine", 7, True, True, "Any Magistrate", "Category A", True),
    ("BNS", "64"): OffenceProfile("BNS", "64", "IPC 376", "Rape", "Min 10 years to Life Imprisonment + Fine", 99, True, False, "Court of Session", "Category B (Heinous)", False),
    ("BNS", "69"): OffenceProfile("BNS", "69", "New", "Sexual Intercourse by Deceitful Means", "Up to 10 years + Fine", 10, True, False, "Court of Session", "Category B", False),
    ("BNS", "78"): OffenceProfile("BNS", "78", "IPC 354D", "Stalking", "Up to 3 years (1st offence, bailable); 5 years (repeat, non-bailable)", 3, True, True, "Any Magistrate", "Category A", True),
    ("BNS", "80"): OffenceProfile("BNS", "80", "IPC 304B", "Dowry Death", "Min 7 years to Life Imprisonment", 99, True, False, "Court of Session", "Category B", False),
    ("BNS", "85"): OffenceProfile("BNS", "85", "IPC 498A", "Cruelty by Husband or Relatives", "Up to 3 years + Fine", 3, True, False, "Magistrate of the First Class", "Category A (Strict Arnesh Kumar / BNSS 35(3) applies)", True),
    ("BNS", "303"): OffenceProfile("BNS", "303(2)", "IPC 379", "Theft", "Up to 3 years or Fine (Community Service for 1st theft < Rs 5,000)", 3, True, False, "Any Magistrate", "Category A", True),
    ("BNS", "304"): OffenceProfile("BNS", "304", "New", "Snatching", "Up to 3 years + Fine", 3, True, False, "Any Magistrate", "Category A", True),
    ("BNS", "308"): OffenceProfile("BNS", "308(2)", "IPC 384", "Extortion", "Up to 7 years + Fine", 7, True, False, "Magistrate of the First Class", "Category A", True),
    ("BNS", "309"): OffenceProfile("BNS", "309(4)", "IPC 392", "Robbery", "Up to 10 years RI + Fine", 10, True, False, "Magistrate of the First Class", "Category B", False),
    ("BNS", "316"): OffenceProfile("BNS", "316(2)", "IPC 406", "Criminal Breach of Trust", "Up to 5 years or Fine or both", 5, True, False, "Magistrate of the First Class", "Category A", True),
    ("BNS", "318"): OffenceProfile("BNS", "318(4)", "IPC 420", "Cheating & Dishonestly Inducing Delivery of Property", "Up to 7 years + Fine", 7, True, False, "Magistrate of the First Class", "Category A (Arnesh Kumar / BNSS 35(3) applies)", True),
    ("BNS", "351"): OffenceProfile("BNS", "351(2)", "IPC 506", "Criminal Intimidation", "Up to 2 years (or 7 years for death/grievous hurt threat)", 2, False, True, "Any Magistrate", "Category A (Bailable under BNSS 478)", True),
    ("BNS", "356"): OffenceProfile("BNS", "356(2)", "IPC 500", "Defamation", "Simple imprisonment up to 2 years, or Fine, or Community Service", 2, False, True, "Magistrate of the First Class", "Category A (Bailable)", True),
    ("IT ACT", "66D"): OffenceProfile("IT Act", "66D", "IT Act 66D", "Cheating by Personation Using Computer Resource (Cyber Fraud)", "Up to 3 years + Fine up to Rs 1 Lakh", 3, True, True, "Any Magistrate", "Category A (Bailable under Sec 77B IT Act)", True),
    ("NI ACT", "138"): OffenceProfile("NI Act", "138", "NI Act 138", "Dishonour of Cheque (Cheque Bounce)", "Up to 2 years or Fine up to 2x Cheque Amount", 2, False, True, "Metropolitan / Judicial Magistrate First Class", "Category A (Bailable, Compoundable)", True),
}


def predict_bail_and_sentencing(sections_input: list[str], facts: str = "", first_time_offender: bool = True) -> dict[str, Any]:
    """Explainable bail, arrest-safeguard, and sentencing analysis for given BNS/IPC/IT/NI sections."""
    matched: list[OffenceProfile] = []
    unmatched: list[str] = []

    for raw in sections_input:
        s = raw.strip()
        if not s:
            continue
        m = re.search(r"(?i)(BNS|IPC|IT\s*Act|NI\s*Act)\s*(?:sec\.?|section)?\s*(\d+[A-Za-z]?)", s)
        if not m:
            m2 = re.search(r"(?i)(\d+[A-Za-z]?)\s*(BNS|IPC|IT\s*Act|NI\s*Act)", s)
            act_raw, sec_raw = (m2.group(2), m2.group(1)) if m2 else ("BNS", re.sub(r"[^0-9A-Za-z]", "", s))
        else:
            act_raw, sec_raw = m.group(1), m.group(2)

        act_norm = re.sub(r"\s+", " ", act_raw.upper())
        sec_norm = sec_raw.upper().split("(")[0]

        # Automatically map IPC -> BNS!
        if act_norm == "IPC":
            conv = convert_law("IPC", sec_norm)
            if conv:
                act_norm = conv[0].new_act.upper()
                sec_norm = conv[0].new_section.upper().split("(")[0]

        prof = OFFENCE_MATRIX.get((act_norm, sec_norm))
        if prof:
            if prof not in matched:
                matched.append(prof)
        else:
            unmatched.append(raw)

    if not matched:
        return {
            "found": False,
            "unmatched_sections": unmatched,
            "detail": "No matching offence found in BNS/IT/NI matrix. Try e.g. 'BNS 318', 'IPC 420', 'BNS 85', 'IPC 498A', 'BNS 103', 'IT Act 66D', 'NI Act 138'.",
        }

    overall_bailable = all(p.bailable for p in matched)
    overall_cognizable = any(p.cognizable for p in matched)
    max_yrs = max(p.max_years for p in matched)
    arnesh_applies = max_yrs <= 7
    highest_court = "Court of Session" if any("Session" in p.triable_by for p in matched) else matched[0].triable_by

    remedies: list[str] = []
    if overall_bailable:
        remedies.append("Bail is a MATTER OF RIGHT under Section 478 BNSS, 2023 (old Section 436 CrPC).")
    else:
        remedies.append("Non-bailable offence: seek Anticipatory Bail under Section 482 BNSS (old CrPC 438) before Sessions/High Court, or Regular Bail under Section 480 / 483 BNSS.")
    if arnesh_applies:
        remedies.append(
            "MANDATORY ARREST SAFEGUARD: Since maximum punishment is <= 7 years, police MUST NOT arrest automatically — Notice of Appearance under Section 35(3) BNSS (old CrPC 41A) and Arnesh Kumar v. State of Bihar (2014) 8 SCC 273 applies."
        )
    if first_time_offender and max_yrs < 99:
        remedies.append(
            "Under Section 479 BNSS, 2023, a first-time undertrial offender who has undergone detention for up to 1/3rd of the maximum sentence is entitled to mandatory bail."
        )
    if "quash" in facts.lower() or "false" in facts.lower():
        remedies.append(
            "If allegations disclose no prima facie offence or are mala fide, move High Court for FIR Quashing under Section 528 BNSS (old CrPC 482) per State of Haryana v. Bhajan Lal, 1992 Supp (1) SCC 335."
        )

    return {
        "found": True,
        "offences": [p.to_dict() for p in matched],
        "unmatched_sections": unmatched,
        "overall_classification": {
            "bailable": overall_bailable,
            "cognizable": overall_cognizable,
            "max_punishment_years": "Life / Death" if max_yrs >= 99 else f"Up to {max_yrs} years",
            "triable_by": highest_court,
            "arnesh_kumar_bnss35_applies": arnesh_applies,
            "satender_antil_category": matched[0].antil_category if max_yrs <= 7 else "Category B / C (Non-Category A)",
        },
        "recommended_remedies": remedies,
        "citations": [
            "Section 35(3) BNSS, 2023",
            "Section 478 / 480 / 482 BNSS, 2023",
            "Arnesh Kumar v. State of Bihar (2014) 8 SCC 273",
            "Satender Kumar Antil v. CBI (2022) 10 SCC 51",
        ],
        "disclaimer": "Explainable statutory matrix for legal research only — judicial discretion applies in every bail hearing.",
    }
