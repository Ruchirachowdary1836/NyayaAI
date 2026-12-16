"""Unit tests for packages/agents (LangGraph orchestrator, 5 specialist roles, tools, drafting, multilingual)."""

from __future__ import annotations

import pytest
from packages.agents import (
    NyayaAgentGraph,
    case_search,
    court_fee_estimator,
    detect_language,
    export_draft_docx,
    export_draft_pdf,
    law_converter_tool,
    limitation_period_calculator,
    render_draft_template,
    route_specialist,
    statute_lookup,
    translate_text,
)


def test_specialist_routing():
    assert route_specialist("Draft an FIR for online UPI fraud") == "legal_drafting"
    assert route_specialist("Review this non-compete clause under Indian Contract Act") == "compliance_review"
    assert route_specialist("What strategy for anticipatory bail under BNSS?") == "case_strategy"
    assert route_specialist("Evaluate my case, my employer withheld salary") == "client_intake"
    assert route_specialist("Explain Article 21 privacy jurisprudence") == "legal_research"
    assert route_specialist("Anything", explicit_role="legal_drafting") == "legal_drafting"


def test_legal_tools():
    sec = statute_lookup("BNS", "103")
    assert sec["found"] and "Murder" in sec["title"]

    cases = case_search("mandatory FIR registration cognizable offence", top_k=2)
    assert cases and any("Lalita Kumari" in c["title"] for c in cases)

    conv = law_converter_tool("IPC", "420")
    assert conv and conv[0]["new_section"] == "318(4)"

    lim = limitation_period_calculator("consumer_complaint", "2025-01-01")
    assert lim["limitation_period"] == "2 years"
    assert lim["expiry_date"] == "2027-01-01"

    fee_consumer = court_fee_estimator(1_500_000, forum="consumer")
    assert fee_consumer["estimated_fee_inr"] == 400
    fee_civil = court_fee_estimator(500_000, forum="civil_court")
    assert fee_civil["estimated_fee_inr"] > 0
    fee_writ = court_fee_estimator(0, forum="writ")
    assert fee_writ["estimated_fee_inr"] == 250


def test_drafting_templates_and_docx_pdf_exports():
    for ttype in ("fir", "legal_notice", "plaint", "writ_petition", "compliance_memo"):
        draft = render_draft_template(
            ttype,
            {
                "complainant": "A. Sharma",
                "respondent": "B. Corp",
                "jurisdiction": "New Delhi",
                "facts": "Contract breach and fraudulent inducement.",
                "sections": "Section 318(4) BNS; Section 73 ICA",
                "relief": "Compensation of Rs 5,00,000.",
            },
        )
        assert draft["title"] and len(draft["content"]) > 100

    docx_bytes = export_draft_docx("FIR Draft", "Paragraph one.\n\nParagraph two.")
    assert docx_bytes[:2] == b"PK"  # valid ZIP/DOCX header

    pdf_bytes = export_draft_pdf("FIR Draft", "Paragraph one.\n\nParagraph two.")
    assert pdf_bytes.startswith(b"%PDF")


@pytest.mark.asyncio
async def test_multilingual_and_langgraph_end_to_end():
    assert detect_language("Section 103 BNS") == "en"
    assert detect_language("धारा 302 हत्या की सजा क्या है?") == "hi"
    assert detect_language("సెక్షన్ 420 మోసం శిక్ష ఏమిటి?") == "te"

    hi_en = await translate_text("धारा 302 हत्या", "hi", "en")
    assert "murder" in hi_en.lower()

    te_en = await translate_text("సెక్షన్ 420 మోసం", "te", "en")
    assert "cheating" in te_en.lower()

    graph = NyayaAgentGraph()
    res = await graph.run("What replaced IPC 420 and what is the limitation period for consumer complaints?")
    assert res["selected_agent"] in {"legal_research", "case_strategy"}
    assert res["verification"]["verified_count"] >= 1
    assert len(res["trace"]) >= 5
    assert "limitation" in res["tool_outputs"]

    events = [ev async for ev in graph.stream("Explain DPDP Act 2023 Section 8 breach notification")]
    event_names = [name for name, _ in events]
    assert "trace" in event_names
    assert "token" in event_names
    assert "complete" in event_names
