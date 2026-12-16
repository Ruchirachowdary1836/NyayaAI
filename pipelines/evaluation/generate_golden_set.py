"""Generate pipelines/evaluation/golden_set.jsonl with 110+ Indian law Q/A items.

Every item is tagged with `review_status: "pending_lawyer_review"` so domain experts
can audit expected sections and reference answers before production sign-off.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from packages.legal_kg.mappings import ALL_MAPPINGS
from packages.rag.corpus import BUILTIN_LEGAL_DOCUMENTS


def build_golden_set() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    idx = 1

    # 1. Direct statute & judgment questions from the curated Indian law corpus (50+ items)
    for doc in BUILTIN_LEGAL_DOCUMENTS:
        short = doc["short_name"]
        sec = doc["section"]
        title = doc["title"]
        doc_id = doc["doc_id"]
        if doc["doc_type"] == "judgment":
            q = f"What did the Supreme Court hold in {title} regarding {doc['chapter'].lower()}?"
            expected = [title]
        elif short == "Constitution":
            q = f"What right or power is guaranteed under Article {sec} of the Constitution of India ({title})?"
            expected = [f"Article {sec}"]
        else:
            q = f"Explain {title} under Section {sec} of {doc['act']} ({short})."
            expected = [f"Section {sec} {short}"]
        items.append(
            {
                "id": f"gs_{idx:03d}",
                "category": doc["short_name"],
                "question": q,
                "expected_doc_ids": [doc_id],
                "expected_sections": expected,
                "reference_answer": doc["text"],
                "review_status": "pending_lawyer_review",
            }
        )
        idx += 1

    # 2. Scenario / issue-spotting questions over the 2023 reforms & statutory mappings (60+ items)
    doc_by_act_sec = {
        (d["short_name"].upper(), d["section"].upper().split("(")[0]): d["doc_id"]
        for d in BUILTIN_LEGAL_DOCUMENTS
        if d["doc_type"] == "statute"
    }
    for m in ALL_MAPPINGS:
        if m.old_section.lower() == "new":
            q = f"Which new BNS 2023 section introduces the offence of {m.subject}?"
        else:
            q = f"Which section in {m.new_act} 2023 replaced {m.old_act} Section {m.old_section} ({m.subject})?"
        base_new = m.new_section.upper().split("(")[0]
        matched_doc = doc_by_act_sec.get((m.new_act.upper(), base_new))
        if matched_doc:
            items.append(
                {
                    "id": f"gs_{idx:03d}",
                    "category": f"{m.old_act}_to_{m.new_act}",
                    "question": q,
                    "expected_doc_ids": [matched_doc],
                    "expected_sections": [f"Section {m.new_section} {m.new_act}"],
                    "reference_answer": f"{m.old_act} {m.old_section} is replaced by {m.new_act} {m.new_section} ({m.subject}): {m.key_changes}",
                    "review_status": "pending_lawyer_review",
                }
            )
            idx += 1

    # 3. Practical legal scenario questions (multi-statute & procedural)
    practical = [
        (
            "What is the limitation period for filing a consumer complaint before a District Consumer Commission?",
            ["cpa_69"],
            ["Section 69 CPA"],
            "Under Section 69 of the Consumer Protection Act, 2019, a consumer complaint must be filed within two years from the date on which the cause of action arose.",
        ),
        (
            "Can a police station refuse to register an FIR because the crime occurred outside its jurisdiction?",
            ["bnss_173", "sc_lalita_kumari_2014"],
            ["Section 173 BNSS"],
            "No. Section 173 BNSS, 2023 explicitly codifies Zero FIR irrespective of territorial area and e-FIR, reinforcing mandatory FIR registration under Lalita Kumari v. Govt. of UP.",
        ),
        (
            "Is a post-employment non-compete clause enforceable in India?",
            ["ica_27"],
            ["Section 27 ICA"],
            "Under Section 27 of the Indian Contract Act, 1872, agreements in restraint of trade are void except for sale of goodwill; post-termination non-compete clauses in employment contracts are generally void.",
        ),
        (
            "What penalty can the Data Protection Board of India impose for failure to maintain reasonable security safeguards under DPDP Act 2023?",
            ["dpdp_33", "dpdp_8"],
            ["Section 33 DPDP Act", "Section 8 DPDP Act"],
            "Under Section 33 and the Schedule of the DPDP Act, 2023, breach of Section 8(5) security safeguard obligations can attract penalties up to Rs 250 crore.",
        ),
        (
            "Is a certificate mandatory for admissibility of secondary electronic evidence like WhatsApp chats or CCTV copies?",
            ["bsa_63", "sc_arjun_panditrao_2020"],
            ["Section 63 BSA"],
            "Yes. Under Section 63(4) BSA, 2023 (superseding Section 65B(4) IEA) and Arjun Panditrao Khotkar v. Kailash Kushanrao Gorantyal, a mandatory certificate with hash value is required for secondary electronic evidence.",
        ),
        (
            "What safeguards prevent automatic arrest in cruelty cases under BNS Section 85 (old IPC 498A)?",
            ["bnss_35", "sc_arnesh_kumar_2014"],
            ["Section 35 BNSS", "Section 85 BNS"],
            "Under Section 35(1) & 35(3) BNSS, 2023 and Arnesh Kumar v. State of Bihar, police must not automatically arrest in offences punishable up to 7 years and must issue a Notice of Appearance.",
        ),
        (
            "Which writ jurisdiction allows a citizen to directly approach the Supreme Court for Fundamental Rights enforcement?",
            ["coi_32"],
            ["Article 32"],
            "Article 32 of the Constitution of India guarantees the right to move the Supreme Court for enforcement of Fundamental Rights through writs including habeas corpus, mandamus, prohibition, quo warranto, and certiorari.",
        ),
        (
            "What is the pecuniary jurisdiction of the District Consumer Commission under the Consumer Protection Act, 2019?",
            ["cpa_34"],
            ["Section 34 CPA"],
            "Under Section 34 CPA, 2019 read with the 2021 Rules, the District Consumer Commission handles complaints where consideration paid does not exceed Rs 50 lakh.",
        ),
        (
            "What offence applies to phishing or UPI/OTP impersonation fraud under the Information Technology Act, 2000?",
            ["ita_66d"],
            ["Section 66D IT Act"],
            "Section 66D of the IT Act, 2000 punishes cheating by personation using a computer resource or communication device with up to 3 years imprisonment and Rs 1 lakh fine.",
        ),
        (
            "Can a High Court quash an FIR if allegations taken at face value disclose no offence?",
            ["bnss_528", "sc_bhajan_lal_1992"],
            ["Section 528 BNSS"],
            "Yes. Under Section 528 BNSS, 2023 (superseding Section 482 CrPC) and State of Haryana v. Bhajan Lal, High Courts may exercise inherent power to quash an FIR where allegations disclose no offence or are mala fide.",
        ),
        (
            "Does BNS 2023 introduce community service as a punishment for petty first-time theft?",
            ["bns_303"],
            ["Section 303 BNS"],
            "Yes. Under Section 303(2) BNS, 2023, first-time conviction for theft of property valued below Rs 5,000 where property is returned/restored is punishable with community service.",
        ),
        (
            "What rights does a Data Principal have to access or erase personal data under DPDP Act 2023?",
            ["dpdp_11", "dpdp_12"],
            ["Section 11 DPDP Act", "Section 12 DPDP Act"],
            "Section 11 grants the right to access a summary of personal data and processor identities; Section 12 grants the right to correction, updating, and erasure of personal data.",
        ),
        (
            "Are police required to video-record searches and seizures under BNSS 2023?",
            ["bnss_105"],
            ["Section 105 BNSS"],
            "Yes. Section 105 BNSS, 2023 mandates audio-video electronic recording of searches and seizures and forwarding the recording without delay to the Magistrate.",
        ),
        (
            "What is the doctrine of frustration of contract under Indian law?",
            ["ica_56"],
            ["Section 56 ICA"],
            "Under Section 56 of the Indian Contract Act, 1872, a contract becomes void when performance becomes impossible or unlawful after formation due to an event the promisor could not prevent.",
        ),
        (
            "What did Justice K.S. Puttaswamy v. Union of India decide on privacy?",
            ["sc_puttaswamy_2017", "coi_21"],
            ["Article 21"],
            "A nine-judge bench in Puttaswamy (2017) 10 SCC 1 held that the Right to Privacy is a fundamental right intrinsic to Article 21, subject to legality, legitimate aim, and proportionality.",
        ),
    ]
    for q, doc_ids, secs, ref in practical:
        items.append(
            {
                "id": f"gs_{idx:03d}",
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
    print(f"Wrote {n} golden evaluation items to pipelines/evaluation/golden_set.jsonl")
