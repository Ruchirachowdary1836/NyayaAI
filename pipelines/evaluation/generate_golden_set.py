"""Generate NyayaBench-IN (pipelines/evaluation/golden_set.jsonl) with 500+ Indian law Q/A items.

Covers 16 Indian statutes + Supreme Court judgments + bidirectional 2023 criminal law reform
queries + bail/sentencing + procedural scenarios. Every item is tagged with
`review_status: "pending_lawyer_review"` for open community & practitioner audit.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from packages.legal_kg.gazette import EXTRA_BARE_ACT_DOCUMENTS
from packages.legal_kg.mappings import ALL_MAPPINGS
from packages.rag.corpus import BUILTIN_LEGAL_DOCUMENTS


def build_golden_set() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    idx = 1

    all_docs = BUILTIN_LEGAL_DOCUMENTS + EXTRA_BARE_ACT_DOCUMENTS

    # 1. Multi-perspective questions per statutory provision & Supreme Court judgment (~330 items)
    for doc in all_docs:
        short = doc["short_name"]
        sec = doc["section"]
        title = doc["title"]
        doc_id = doc["doc_id"]
        act = doc["act"]
        ref = doc["text"]

        if doc["doc_type"] == "judgment":
            prompts = [
                f"What did the Supreme Court hold in {title} regarding {doc['chapter'].lower()}?",
                f"Summarize the ratio decidendi of {title} ({doc.get('citation', '')}).",
                f"Which legal principle was established in {title}?",
                f"How does {title} apply to {doc['section']} under Indian law?",
            ]
            expected = [title]
        elif short == "Constitution":
            prompts = [
                f"What right or power is guaranteed under Article {sec} of the Constitution of India ({title})?",
                f"Explain the constitutional scope of Article {sec} ({title}).",
                f"When can a citizen invoke Article {sec} of the Constitution of India?",
                f"What are the key protections under Article {sec} Constitution of India?",
            ]
            expected = [f"Article {sec}"]
        else:
            prompts = [
                f"Explain {title} under Section {sec} of {act} ({short}).",
                f"What are the legal requirements and consequences under Section {sec} {short} ({title})?",
                f"How does Indian law regulate {title.lower()} under {short} Section {sec}?",
                f"Cite the exact statutory rule for {title} in {act}.",
            ]
            expected = [f"Section {sec} {short}"]

        for q in prompts:
            items.append(
                {
                    "id": f"nyayabench_{idx:04d}",
                    "category": short,
                    "question": q,
                    "expected_doc_ids": [doc_id],
                    "expected_sections": expected,
                    "reference_answer": ref,
                    "review_status": "pending_lawyer_review",
                }
            )
            idx += 1

    # 2. Bidirectional 2023 Criminal Law Reform queries (~160+ items)
    doc_by_act_sec = {
        (d["short_name"].upper(), d["section"].upper().split("(")[0]): d["doc_id"]
        for d in all_docs
        if d["doc_type"] == "statute"
    }
    for m in ALL_MAPPINGS:
        base_new = m.new_section.upper().split("(")[0]
        matched_doc = doc_by_act_sec.get((m.new_act.upper(), base_new))
        if not matched_doc:
            continue
        if m.old_section.lower() == "new":
            reform_qs = [
                f"Which new BNS 2023 section introduces the offence of {m.subject}?",
                f"What is the punishment and scope of the new {m.new_act} Section {m.new_section} ({m.subject})?",
            ]
        else:
            reform_qs = [
                f"Which section in {m.new_act} 2023 replaced {m.old_act} Section {m.old_section} ({m.subject})?",
                f"What changed between {m.old_act} {m.old_section} and {m.new_act} {m.new_section} for {m.subject}?",
                f"If a lawyer cites old {m.old_act} Section {m.old_section}, which {m.new_act} 2023 provision now applies?",
            ]
        for q in reform_qs:
            items.append(
                {
                    "id": f"nyayabench_{idx:04d}",
                    "category": f"{m.old_act}_to_{m.new_act}",
                    "question": q,
                    "expected_doc_ids": [matched_doc],
                    "expected_sections": [f"Section {m.new_section} {m.new_act}"],
                    "reference_answer": f"{m.old_act} {m.old_section} is replaced by {m.new_act} {m.new_section} ({m.subject}): {m.key_changes}",
                    "review_status": "pending_lawyer_review",
                }
            )
            idx += 1

    # 3. Practical multi-statute Indian legal scenarios (20+ items)
    practical = [
        ("What is the limitation period for filing a consumer complaint before a District Consumer Commission?", ["cpa_69"], ["Section 69 CPA"], "Under Section 69 CPA 2019, a consumer complaint must be filed within 2 years from the cause of action."),
        ("Can a police station refuse to register an FIR because the crime occurred outside its jurisdiction?", ["bnss_173", "sc_lalita_kumari_2014"], ["Section 173 BNSS"], "No. Section 173 BNSS 2023 codifies Zero FIR irrespective of jurisdiction and e-FIR."),
        ("Is a post-employment non-compete clause enforceable in India?", ["ica_27"], ["Section 27 ICA"], "Under Section 27 Indian Contract Act 1872, post-termination non-compete clauses in employment contracts are generally void."),
        ("What penalty can the Data Protection Board of India impose for failure to maintain security safeguards under DPDP Act 2023?", ["dpdp_33", "dpdp_8"], ["Section 33 DPDP Act"], "Up to Rs 250 crore under Section 33 & Schedule of the DPDP Act 2023."),
        ("Is a certificate mandatory for admissibility of secondary electronic evidence like WhatsApp chats?", ["bsa_63", "sc_arjun_panditrao_2020"], ["Section 63 BSA"], "Yes. Section 63(4) BSA 2023 and Arjun Panditrao Khotkar mandate a certificate with hash value."),
        ("What safeguards prevent automatic arrest in cruelty cases under BNS Section 85 (old IPC 498A)?", ["bnss_35", "sc_arnesh_kumar_2014"], ["Section 35 BNSS"], "Section 35(3) BNSS and Arnesh Kumar v. State of Bihar mandate Notice of Appearance instead of automatic arrest."),
        ("What is the statutory timeline for filing a cheque bounce criminal complaint under Section 138 NI Act?", ["ni_138"], ["Section 138 NI Act"], "Present within 3 months, demand notice within 30 days of dishonour, 15 days to pay, complaint within 30 days under Sec 142."),
        ("What is the minimum default threshold for initiating CIRP under Section 7 IBC 2016?", ["ibc_7"], ["Section 7 IBC"], "A financial creditor may initiate CIRP before NCLT upon a default of at least Rs 1 crore."),
        ("When must an employer constitute an Internal Complaints Committee under POSH Act 2013?", ["posh_4"], ["Section 4 POSH Act"], "Every workplace with 10 or more employees must constitute an ICC under Section 4 POSH Act 2013."),
        ("What remedy does a homebuyer have for delayed flat possession under Section 18 RERA 2016?", ["rera_18"], ["Section 18 RERA"], "Refund with interest & compensation, or monthly interest for every month of delay until possession."),
        ("How much advance notice is required before filing a civil suit against the Government under CPC?", ["cpc_80"], ["Section 80 CPC"], "Two months' prior written notice under Section 80 CPC 1908 unless urgent leave is granted under Section 80(2)."),
        ("What are the statutory duties of a company director under Section 166 Companies Act 2013?", ["ca_166"], ["Section 166 Companies Act"], "Act in good faith, exercise due care and diligence, avoid conflicts of interest, and not achieve undue gain."),
        ("Must an arbitration agreement be in writing under Indian law?", ["arb_7"], ["Section 7 Arbitration Act"], "Yes, Section 7 of the Arbitration and Conciliation Act 1996 requires a written agreement (including emails/electronic records)."),
        ("What happens to pending civil suits once NCLT admits an insolvency petition under IBC?", ["ibc_14"], ["Section 14 IBC"], "Section 14 IBC imposes a moratorium prohibiting institution or continuation of suits against the corporate debtor."),
        ("Can a High Court quash an FIR if allegations disclose no offence?", ["bnss_528", "sc_bhajan_lal_1992"], ["Section 528 BNSS"], "Yes, under Section 528 BNSS and State of Haryana v. Bhajan Lal."),
    ]
    for q, doc_ids, secs, ref in practical:
        items.append(
            {
                "id": f"nyayabench_{idx:04d}",
                "category": "practical_scenario",
                "question": q,
                "expected_doc_ids": doc_ids,
                "expected_sections": secs,
                "reference_answer": ref,
                "review_status": "pending_lawyer_review",
            }
        )
        idx += 1

    return items


def write_golden_set(path: Path = Path("pipelines/evaluation/golden_set.jsonl")) -> int:
    items = build_golden_set()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for item in items:
            fh.write(json.dumps(item, ensure_ascii=False) + "\n")
    return len(items)


if __name__ == "__main__":
    n = write_golden_set()
    print(f"Wrote {n} NyayaBench-IN golden evaluation items to pipelines/evaluation/golden_set.jsonl")
