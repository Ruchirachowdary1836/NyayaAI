"""Case-name citations must reach the verifier and match on both parties."""

from __future__ import annotations

import pytest
from packages.agents.frontier import audit_court_filing
from packages.rag.corpus import load_builtin_chunks
from packages.rag.verifier import (
    CitationVerifier,
    case_names_match,
    extract_citations,
    split_sentences,
)


def _cases(text: str) -> list[str]:
    return [c.raw for c in extract_citations(text) if c.kind == "case"]


def test_sentence_split_keeps_case_names_and_initials_whole():
    assert split_sentences("Under Harish Menon v. State of Gujarat, bail is a right. It was granted.") == [
        "Under Harish Menon v. State of Gujarat, bail is a right.",
        "It was granted.",
    ]
    assert len(split_sentences("In Justice K. S. Puttaswamy v. Union of India privacy was upheld.")) == 1


@pytest.mark.parametrize(
    "text",
    [
        "Reliance is placed on Harish Menon v. State of Gujarat, (2019) 4 SCC 112.",
        "Under Sunrise Polymers vs. State of Odisha, the FIR must be quashed.",
        "Under Arnesh Kumar v. State of Nagaland, police must not automatically arrest.",
        "See Harish Basu v. State of West Bengal.",
        "Kumar v. State of Bihar applies.",
        "Following Arnesh Kumar v. State of Bihar and Harish Menon v. State of Gujarat, bail is due.",
    ],
)
def test_firewall_blocks_unknown_or_altered_cases(text: str):
    audit = audit_court_filing(text)
    assert audit["fabricated_count"] == 1
    assert audit["firewall_status"].startswith("BLOCKED")


@pytest.mark.parametrize(
    "text",
    [
        "Under Arnesh Kumar v. State of Bihar, police must not automatically arrest.",
        "As held in Lalita Kumari v. Govt. of U.P., registration of an FIR is mandatory.",
        "In D. K. Basu vs. State of West Bengal the Court laid down safeguards.",
        "Under Justice K.S. Puttaswamy (Retd.) v. Union of India, privacy is protected.",
        "State v. Bhajan Lal lists the categories.",
        "IN THE HIGH COURT OF DELHI\nArnesh Kumar v. State of Bihar applies.",
        # Known to the precedent table only, not the corpus
        "Navtej Singh Johar v. Union of India decriminalised it.",
    ],
)
def test_firewall_accepts_known_cases(text: str):
    assert audit_court_filing(text)["fabricated_count"] == 0


def test_known_overruled_case_is_overruled_not_fabricated():
    audit = audit_court_filing("Relying on Shafhi Mohammad v. State of Himachal Pradesh, no certificate is needed.")
    assert (audit["overruled_count"], audit["fabricated_count"]) == (1, 0)


def test_verifier_reports_unknown_case_as_not_found():
    report = CitationVerifier(load_builtin_chunks()).verify(
        "Under Harish Menon v. State of Gujarat, the right to privacy is protected.", []
    )
    assert report.not_found_count == 1


def test_consecutive_cases_are_extracted_separately():
    assert _cases("See Arnesh Kumar v. State of Bihar and Shreya Singhal v. Union of India.") == [
        "Arnesh Kumar v. State of Bihar",
        "Shreya Singhal v. Union of India",
    ]


def test_every_builtin_judgment_matches_itself_and_only_itself():
    titles = [c.title for c in load_builtin_chunks() if c.doc_type == "judgment"]
    for a in titles:
        assert [b for b in titles if case_names_match(a, b)] == [a]
