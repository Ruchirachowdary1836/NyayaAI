"""Unit tests for packages/legal_kg (Law Converter & Legal Knowledge Graph)."""

from __future__ import annotations

from packages.legal_kg import convert_law, get_default_kg, list_mappings, search_mappings


def test_ipc_to_bns_mappings():
    cases = [
        ("IPC", "302", "BNS", "103"),
        ("IPC", "420", "BNS", "318(4)"),
        ("IPC", "498A", "BNS", "85"),
        ("IPC", "379", "BNS", "303(2)"),
        ("IPC", "124A", "BNS", "152"),
    ]
    for old_act, old_sec, new_act, new_sec in cases:
        res = convert_law(old_act, old_sec)
        assert res, f"Expected mapping for {old_act} {old_sec}"
        assert res[0].new_act == new_act
        assert res[0].new_section == new_sec


def test_bidirectional_crpc_bnss_and_iea_bsa():
    fir = convert_law("CrPC", "154")
    assert fir and fir[0].new_act == "BNSS" and fir[0].new_section == "173"

    reverse_fir = convert_law("BNSS", "173")
    assert reverse_fir and reverse_fir[0].old_act == "CrPC" and reverse_fir[0].old_section == "154"

    elec = convert_law("IEA", "65B")
    assert elec and elec[0].new_act == "BSA" and elec[0].new_section == "63"

    reverse_elec = convert_law("BSA", "63")
    assert reverse_elec and reverse_elec[0].old_act == "IEA" and reverse_elec[0].old_section == "65B"


def test_search_and_list_mappings():
    hits = search_mappings("Section 420 IPC")
    assert hits and hits[0].new_section == "318(4)"

    topic_hits = search_mappings("anticipatory bail")
    assert any(m.new_section == "482" and m.new_act == "BNSS" for m in topic_hits)

    bns_only = list_mappings("BNS")
    assert len(bns_only) >= 35
    assert all(m.new_act == "BNS" for m in bns_only)


def test_knowledge_graph_traversal():
    kg = get_default_kg()
    stats = kg.stats()
    assert stats["acts"] >= 10
    assert stats["sections"] >= 100
    assert stats["judgments"] >= 8
    assert stats["edges"] >= 50

    sup = kg.get_superseding_sections("IPC:302")
    assert sup and sup[0]["new_section_id"] == "BNS:103"

    judgments = kg.get_judgments_citing_section("CONSTITUTION:21")
    assert any("Puttaswamy" in j.case_name for j in judgments)

    cited = kg.get_sections_cited_by_judgment("SC:ARNESH_KUMAR_2014")
    assert any(s.section_id == "BNSS:35(3)" for s in cited)

    sub = kg.export_subgraph("BNS")
    assert sub["acts"] and sub["sections"]
