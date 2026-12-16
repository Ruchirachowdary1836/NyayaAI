"""Legal domain tools exposed to NyayaAI LangGraph agents."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from packages.legal_kg.mappings import convert_law, search_mappings
from packages.rag.retriever import RetrievalFilters, get_default_retriever


def statute_lookup(act: str, section: str) -> dict[str, Any]:
    """Look up an exact statutory section from the indexed corpus and KG."""
    retriever = get_default_retriever()
    chunk = retriever.lookup_section(act, section)
    mappings = convert_law(act, section)
    if chunk is not None:
        return {
            "found": True,
            "canonical_ref": chunk.canonical_ref,
            "act": chunk.act,
            "chapter": chunk.chapter,
            "section": chunk.section,
            "title": chunk.title,
            "text": chunk.text,
            "supersedes": chunk.supersedes,
            "mappings": [m.to_dict() for m in mappings],
        }
    if mappings:
        return {
            "found": True,
            "canonical_ref": f"{mappings[0].new_act} {mappings[0].new_section}",
            "mappings": [m.to_dict() for m in mappings],
            "text": f"{mappings[0].subject}: {mappings[0].summary} Changes: {mappings[0].key_changes}",
        }
    return {"found": False, "query": f"{act} {section}", "mappings": []}


def case_search(query: str, top_k: int = 3) -> list[dict[str, Any]]:
    """Search Supreme Court and High Court judgments in the legal corpus."""
    retriever = get_default_retriever()
    hits = retriever.search(query, top_k=top_k, mode="hybrid_rerank", filters=RetrievalFilters(doc_type="judgment"))
    return [h.to_dict() for h in hits]


def law_converter_tool(query_or_act: str, section: str | None = None) -> list[dict[str, Any]]:
    """Convert IPC<->BNS, CrPC<->BNSS, or IEA<->BSA sections."""
    if section:
        matches = convert_law(query_or_act, section)
    else:
        matches = search_mappings(query_or_act)
    return [m.to_dict() for m in matches[:10]]


_LIMITATION_RULES: dict[str, tuple[int, str, str]] = {
    "consumer_complaint": (730, "2 years", "Section 69, Consumer Protection Act, 2019"),
    "breach_of_contract": (1095, "3 years", "Article 55, Limitation Act, 1963"),
    "money_recovery": (1095, "3 years", "Article 19 / 21, Limitation Act, 1963"),
    "specific_performance": (1095, "3 years", "Article 54, Limitation Act, 1963"),
    "immovable_property": (4380, "12 years", "Article 65, Limitation Act, 1963"),
    "tort_defamation": (365, "1 year", "Article 75 / 76, Limitation Act, 1963"),
    "cheque_bounce_complaint": (30, "30 days from expiry of 15-day statutory demand notice", "Section 142(1)(b), Negotiable Instruments Act, 1881"),
    "high_court_civil_appeal": (90, "90 days from decree/order", "Article 116(a), Limitation Act, 1963"),
    "supreme_court_slp": (90, "90 days from High Court judgment", "Article 133(c), Limitation Act, 1963"),
    "criminal_minor_offence": (365, "1 year (offences punishable up to 1 year)", "Section 514 BNSS, 2023 (old Section 468 CrPC)"),
}


def limitation_period_calculator(matter_type: str, cause_of_action_iso: str | None = None) -> dict[str, Any]:
    """Calculate statutory limitation deadline under Indian law."""
    key = matter_type.strip().lower().replace(" ", "_")
    days, period_label, authority = _LIMITATION_RULES.get(
        key,
        (1095, "3 years (residuary civil period)", "Article 113, Limitation Act, 1963"),
    )
    start = date.fromisoformat(cause_of_action_iso) if cause_of_action_iso else date.today()
    deadline = start + timedelta(days=days)
    remaining = (deadline - date.today()).days
    return {
        "matter_type": key,
        "cause_of_action_date": start.isoformat(),
        "limitation_period": period_label,
        "expiry_date": deadline.isoformat(),
        "days_remaining": remaining,
        "is_time_barred": remaining < 0,
        "authority": authority,
        "condonation_note": "Condonation of delay may be sought for sufficient cause under Section 5 Limitation Act (appeals/applications) or Section 69(2) CPA 2019.",
    }


def court_fee_estimator(claim_amount_inr: float, forum: str = "civil_court", state: str = "Delhi") -> dict[str, Any]:
    """Estimate filing court fee in INR for Indian Consumer Commissions, Civil Courts, and Writ Petitions."""
    forum_l = forum.strip().lower()
    amount = max(0.0, float(claim_amount_inr))

    if "consumer" in forum_l:
        if amount <= 500_000:
            fee, bench = 0, "District Consumer Commission (nil fee up to Rs 5 lakh)"
        elif amount <= 1_000_000:
            fee, bench = 200, "District Consumer Commission"
        elif amount <= 2_000_000:
            fee, bench = 400, "District Consumer Commission"
        elif amount <= 5_000_000:
            fee, bench = 1_000, "District Consumer Commission"
        elif amount <= 10_000_000:
            fee, bench = 2_000, "State Consumer Commission (SCDRC)"
        elif amount <= 20_000_000:
            fee, bench = 2_500, "State Consumer Commission (SCDRC)"
        else:
            fee, bench = 7_500, "National Consumer Commission (NCDRC)"
        return {
            "forum": bench,
            "state": state,
            "claim_amount_inr": amount,
            "estimated_fee_inr": fee,
            "basis": "Consumer Protection (Consumer Disputes Redressal Commissions) Rules, 2020 (Rule 7)",
        }

    if "writ" in forum_l or "high_court" in forum_l:
        fee = 500 if "supreme" in forum_l else 250
        return {
            "forum": "Supreme Court (Article 32)" if "supreme" in forum_l else f"{state} High Court (Article 226)",
            "state": state,
            "claim_amount_inr": amount,
            "estimated_fee_inr": fee,
            "basis": "Fixed petition court fee (indicative; verify state Court Fees Act schedule)",
        }

    # Indicative ad-valorem civil court fee (approx 1%-4% slabbed)
    civil_fee: float
    if amount <= 100_000:
        civil_fee = round(max(500.0, amount * 0.03), 2)
    elif amount <= 1_000_000:
        civil_fee = round(3_000 + (amount - 100_000) * 0.02, 2)
    else:
        civil_fee = round(21_000 + (amount - 1_000_000) * 0.01, 2)
    return {
        "forum": f"Civil Court ({state})",
        "state": state,
        "claim_amount_inr": amount,
        "estimated_fee_inr": civil_fee,
        "basis": "Indicative ad-valorem slab under Court Fees Act, 1870 (state amendments vary)",
    }
