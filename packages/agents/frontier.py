"""Six Frontier Indian Legal AI Engines for NyayaAI:
1. Adversarial 3-Agent Moot Court Simulator (Your Counsel vs Opposing Counsel vs The Bench)
2. Live Statutory Counterfactual Engine (Pre vs Post 1 July 2024: Art. 20(1) & BNSS §531)
3. Zero-Hallucination Court-Filing Citation Firewall (Repealed / Overruled / Fabricated + Signed PDF + Fixed DOCX)
4. Interactive Statute & Precedent Knowledge Graph Explorer Data
5. Section 63(4) BSA Electronic Evidence SHA-256 Schedule Certificate Generator (PDF & DOCX)
6. Automated Limitation, Court-Fee & Forum Router ("Where Do I File Today?")
"""

from __future__ import annotations

import hashlib
import re
from datetime import UTC, date, datetime
from typing import Any

from packages.agents.bail_matrix import predict_bail_and_sentencing
from packages.agents.drafting import export_draft_docx, export_draft_pdf
from packages.agents.tools import court_fee_estimator, limitation_period_calculator
from packages.legal_kg.graph import get_default_kg
from packages.legal_kg.mappings import convert_law
from packages.legal_kg.precedents import check_cited_precedents, list_precedent_graph
from packages.rag.retriever import get_default_retriever
from packages.rag.verifier import CitationVerifier, extract_citations

_TRANSITION_DATE = date(2024, 7, 1)
_OLD_ACT_SEC_RE = re.compile(r"(?i)\b(IPC|CrPC|Cr\.P\.C\.?|IEA)\s*(?:sec\.?|section)?\s*(\d+[A-Za-z]?)\b")
_OLD_SEC_ACT_RE = re.compile(r"(?i)\b(?:sec\.?|section|s\.)\s*(\d+[A-Za-z]?)\s*(?:of\s+(?:the\s+)?)?(IPC|CrPC|Cr\.P\.C\.?|IEA)\b")


def _find_old_statutes(text: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for act, sec in _OLD_ACT_SEC_RE.findall(text):
        key = (act.upper().replace(".", ""), sec.upper())
        if key not in seen:
            seen.add(key)
            found.append((act, sec))
    for sec, act in _OLD_SEC_ACT_RE.findall(text):
        key = (act.upper().replace(".", ""), sec.upper())
        if key not in seen:
            seen.add(key)
            found.append((act, sec))
    return found


# =============================================================================
# 1. ADVERSARIAL 3-AGENT MOOT COURT SIMULATOR
# =============================================================================
def run_moot_court(draft_text: str, filing_type: str = "Writ Petition", forum: str = "High Court") -> dict[str, Any]:
    """Simulate a 3-agent Indian courtroom stress-test: Your Counsel -> Opposing Counsel -> The Bench."""
    low = draft_text.lower()
    prec_audit = check_cited_precedents(draft_text)
    repealed_hits = _find_old_statutes(draft_text)

    # Agent 1: Your Counsel (identifies strongest legal anchors)
    strengths: list[str] = []
    if any(k in low for k in ("article 21", "article 14", "article 19", "article 226", "article 32")):
        strengths.append("Invokes constitutional fundamental rights and writ jurisdiction directly.")
    if any(k in low for k in ("bns", "bnss", "bsa", "dpdp")):
        strengths.append("Correctly anchors submissions in India's 2023 statutory framework (BNS/BNSS/BSA/DPDP).")
    if any(k in low for k in ("arnesh kumar", "lalita kumari", "puttaswamy", "bhajan lal", "satender")):
        strengths.append("Relies on binding Supreme Court precedent.")
    if not strengths:
        strengths.append("Articulates factual grievance and seeks judicial relief from the Court.")

    # Agent 2: Opposing Counsel (aggressively attacks vulnerabilities)
    attacks: list[dict[str, str]] = []
    if prec_audit["overruled_count"] > 0:
        for alert in prec_audit["overruled_alerts"]:
            attacks.append(
                {
                    "ground": "Reliance on Overruled Precedent (Fatal)",
                    "argument": f"Petitioner cites {alert['case_name']} {alert['citation']}, which was expressly overruled by {alert['affecting_case']}. This undermines credibility before the Bench.",
                    "authority": f"{alert['affecting_case']} {alert['affecting_citation']}",
                }
            )
    if repealed_hits and "bns" not in low and "bnss" not in low:
        sample = ", ".join(f"{a.upper()} {s}" for a, s in repealed_hits[:3])
        attacks.append(
            {
                "ground": "Misquoted Repealed Criminal Statutes",
                "argument": f"Filing cites repealed provisions ({sample}) without clarifying Section 531 BNSS applicability or corresponding BNS/BNSS 2023 sections.",
                "authority": "Section 531 BNSS, 2023",
            }
        )
    if "writ" in filing_type.lower() and "alternative remedy" not in low:
        attacks.append(
            {
                "ground": "Availability of Efficacious Alternative Remedy",
                "argument": "Under Article 226, the High Court ordinarily declines writ jurisdiction when statutory appeal/remedy exists unless violation of natural justice or fundamental rights is shown.",
                "authority": "Whirlpool Corporation v. Registrar of Trade Marks, (1998) 8 SCC 1",
            }
        )
    if "limitation" not in low and "within time" not in low:
        attacks.append(
            {
                "ground": "Limitation & Delay / Laches",
                "argument": "Draft omits an explicit limitation paragraph or explanation of delay/laches under the Limitation Act, 1963.",
                "authority": "Section 3, Limitation Act, 1963",
            }
        )
    if ("electronic" in low or "whatsapp" in low or "email" in low or "cctv" in low) and "63" not in low:
        attacks.append(
            {
                "ground": "Inadmissible Electronic Evidence",
                "argument": "Draft relies on digital/electronic records without annexing a mandatory Section 63(4) BSA, 2023 hash certificate.",
                "authority": "Arjun Panditrao Khotkar v. Kailash Kushanrao Gorantyal, (2020) 7 SCC 1",
            }
        )
    if "fir" in low and "175(3)" not in low and "superintendent" not in low and "sp" not in low:
        attacks.append(
            {
                "ground": "Non-Compliance with BNSS §175(3) Pre-Condition",
                "argument": "Before approaching a Magistrate for FIR direction under BNSS §175(3), prior application to the Superintendent of Police under §173(4) and a sworn affidavit are mandatory.",
                "authority": "Section 175(3) BNSS, 2023; Priyanka Srivastava v. State of UP, (2015) 6 SCC 287",
            }
        )
    if not attacks:
        attacks.append(
            {
                "ground": "Territorial Jurisdiction & Evidentiary Proof",
                "argument": "Respondent will put the Petitioner to strict proof of territorial cause of action and documentary annexures.",
                "authority": "Section 20 CPC / Article 226(2) Constitution",
            }
        )

    # Agent 3: The Bench (Judge Agent — scores admissibility & asks tough bench questions)
    score = 92
    score -= prec_audit["overruled_count"] * 25
    score -= min(len(attacks), 4) * 8
    if len(draft_text.strip()) < 120:
        score -= 15
    score = max(15, min(98, score))

    bench_questions = [
        f"Counsel, please point to the exact paragraph establishing {forum} territorial and pecuniary jurisdiction.",
        "Have you exhausted statutory alternative remedies before invoking this forum's jurisdiction?",
        "Are all statutory citations aligned with post-1 July 2024 BNS/BNSS/BSA 2023 provisions and accompanied by verified annexures?",
    ]
    if prec_audit["overruled_count"] > 0:
        bench_questions.insert(
            0,
            f"Counsel, why does your brief cite {prec_audit['overruled_alerts'][0]['case_name']} when it stands expressly overruled by the Supreme Court?",
        )

    fixes = [f"Address '{a['ground']}' by citing {a['authority']}." for a in attacks]

    return {
        "filing_type": filing_type,
        "forum": forum,
        "admissibility_score": score,
        "verdict_band": "STRONG FILING" if score >= 78 else ("NEEDS AMENDMENTS" if score >= 55 else "HIGH RISK OF DISMISSAL"),
        "your_counsel": {
            "role": "Petitioner / Applicant Counsel",
            "strengths": strengths,
        },
        "opposing_counsel": {
            "role": "Respondent / State Opposing Counsel",
            "attack_count": len(attacks),
            "attacks": attacks,
        },
        "the_bench": {
            "role": f"Hon'ble Bench ({forum})",
            "bench_questions": bench_questions,
            "recommended_fixes": fixes,
        },
    }


# =============================================================================
# 2. LIVE STATUTORY COUNTERFACTUAL ENGINE (PRE VS POST 1 JULY 2024)
# =============================================================================
def run_statutory_counterfactual(
    offence_date_iso: str,
    sections: list[str],
    facts: str = "",
) -> dict[str, Any]:
    """Determine IPC/CrPC/IEA vs BNS/BNSS/BSA applicability under BNSS §531 & Article 20(1)."""
    off_date = date.fromisoformat(offence_date_iso)
    is_post_reform = off_date >= _TRANSITION_DATE

    mappings: list[dict[str, Any]] = []
    for raw in sections:
        m = re.search(r"(?i)(IPC|BNS|CrPC|BNSS|IEA|BSA)\s*(?:sec\.?|section)?\s*(\d+[A-Za-z]?)", raw)
        if m:
            found = convert_law(m.group(1), m.group(2))
            if found:
                mappings.append(found[0].to_dict())

    bail_info = predict_bail_and_sentencing(sections, facts=facts)

    governing_substantive = "Bharatiya Nyaya Sanhita, 2023 (BNS)" if is_post_reform else "Indian Penal Code, 1860 (IPC)"
    governing_procedure = (
        "Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS) & BSA 2023"
        if is_post_reform
        else "BNSS 2023 for FIRs/trials initiated on/after 1 July 2024; CrPC 1973 saved for pending inquiries/trials before 1 July 2024 (Section 531 BNSS)"
    )

    comparison_matrix = [
        {
            "dimension": "Substantive Penal Code",
            "pre_july_2024": "Indian Penal Code, 1860 (protected by Article 20(1) — no ex-post-facto harsher penalty)",
            "post_july_2024": "Bharatiya Nyaya Sanhita, 2023 (includes new offences: Organised Crime §111, Snatching §304, Mob Lynching §103(2))",
        },
        {
            "dimension": "FIR Registration",
            "pre_july_2024": "CrPC Section 154 (oral/written at jurisdictional PS; Lalita Kumari)",
            "post_july_2024": "BNSS Section 173 (statutory Zero FIR nationwide, e-FIR signed within 3 days, 14-day preliminary enquiry for 3–7 yr offences)",
        },
        {
            "dimension": "Police Custody Remand",
            "pre_july_2024": "CrPC Section 167 (max 15 days police custody strictly within first 15 days of arrest)",
            "post_july_2024": "BNSS Section 187 (15 days police custody permitted in whole or in parts during first 40 days of 60-day or 60 days of 90-day detention)",
        },
        {
            "dimension": "Electronic Evidence",
            "pre_july_2024": "Indian Evidence Act Section 65B(4) certificate",
            "post_july_2024": "BSA Section 63(4) standardized Schedule certificate with mandatory SHA-256/MD5 hash value + expert signature",
        },
        {
            "dimension": "Search & Seizure",
            "pre_july_2024": "CrPC Section 100 (two independent panchnama witnesses)",
            "post_july_2024": "BNSS Section 105 (mandatory audio-video electronic recording of search/seizure forwarded to Magistrate)",
        },
        {
            "dimension": "Trial & Bail Timelines",
            "pre_july_2024": "No fixed statutory deadline for framing charge or chargesheet victim updates",
            "post_july_2024": "60-day charge framing (§251), 90-day victim progress update (§193), first-time undertrial 1/3rd sentence bail (§479)",
        },
    ]

    return {
        "offence_date": off_date.isoformat(),
        "transition_cutoff": _TRANSITION_DATE.isoformat(),
        "regime": "POST_REFORM_BNS_BNSS_BSA" if is_post_reform else "PRE_REFORM_TRANSITIONAL_IPC",
        "governing_substantive_law": governing_substantive,
        "governing_procedural_law": governing_procedure,
        "article_20_1_note": (
            "Offence occurred on/after 1 July 2024: BNS 2023 penalties apply in full."
            if is_post_reform
            else "CRITICAL Article 20(1) Protection: Because the alleged offence occurred BEFORE 1 July 2024, the accused cannot be subjected to a harsher punishment introduced under BNS 2023 than what existed under IPC 1860 on the date of offence."
        ),
        "section_mappings": mappings,
        "comparison_matrix": comparison_matrix,
        "bail_preview": bail_info,
    }


# =============================================================================
# 3. ZERO-HALLUCINATION COURT-FILING CITATION FIREWALL
# =============================================================================
def audit_court_filing(text: str, title: str = "Court Filing") -> dict[str, Any]:
    """Audit every citation in a brief/petition for Repealed, Overruled, and Fabricated authorities."""
    retriever = get_default_retriever()
    verifier = CitationVerifier(retriever.chunks)

    extracted = extract_citations(text)
    passages = retriever.search(text[:800], top_k=5, mode="hybrid_rerank")
    ver_report = verifier.verify(text, passages)
    prec_audit = check_cited_precedents(text)

    repealed_issues: list[dict[str, str]] = []
    fixed_text = text
    for act_raw, sec_raw in _find_old_statutes(text):
        conv = convert_law(act_raw, sec_raw)
        if conv:
            m = conv[0]
            repealed_issues.append(
                {
                    "cited": f"{act_raw} {sec_raw}",
                    "replacement": f"{m.new_act} Section {m.new_section} ({m.subject})",
                    "note": m.key_changes,
                }
            )
            replacement_str = f"{m.new_act} Section {m.new_section} (corresponding to old {m.old_act} {m.old_section})"
            p1 = re.compile(rf"(?i)\b{re.escape(act_raw)}\s*(?:sec\.?|section)?\s*{re.escape(sec_raw)}\b")
            p2 = re.compile(rf"(?i)\b(?:sec\.?|section|s\.)\s*{re.escape(sec_raw)}\s*(?:of\s+(?:the\s+)?)?{re.escape(act_raw)}\b")
            fixed_text = p1.sub(replacement_str, fixed_text, count=1)
            fixed_text = p2.sub(replacement_str, fixed_text, count=1)

    fabricated = [
        c.to_dict()
        for claim in ver_report.claims
        for c in claim.citations
        if not c.exists_in_corpus
    ]

    total_issues = len(repealed_issues) + prec_audit["overruled_count"] + len(fabricated)
    firewall_status = "PASS — READY FOR FILING" if total_issues == 0 else (
        "BLOCKED — CRITICAL CITATION DEFECTS" if (prec_audit["overruled_count"] > 0 or len(fabricated) > 0) else "WARNING — UPDATE REPEALED SECTIONS"
    )
    audit_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16].upper()

    return {
        "title": title,
        "audit_id": f"NYAYA-FW-{audit_hash}",
        "audited_at": datetime.now(UTC).isoformat(),
        "firewall_status": firewall_status,
        "citations_extracted": len(extracted),
        "repealed_count": len(repealed_issues),
        "overruled_count": prec_audit["overruled_count"],
        "fabricated_count": len(fabricated),
        "repealed_citations": repealed_issues,
        "overruled_judgments": prec_audit["overruled_alerts"],
        "fabricated_citations": fabricated,
        "fixed_text": fixed_text,
    }


def export_firewall_certificate_pdf(audit: dict[str, Any]) -> bytes:
    lines = [
        f"Audit Certificate ID: {audit['audit_id']}",
        f"Document Audited: {audit['title']}",
        f"Timestamp (UTC): {audit['audited_at']}",
        f"Firewall Verdict: {audit['firewall_status']}",
        "",
        f"Summary: {audit['citations_extracted']} citations scanned | "
        f"Repealed: {audit['repealed_count']} | Overruled: {audit['overruled_count']} | Fabricated/Not Found: {audit['fabricated_count']}",
        "",
    ]
    if audit["overruled_judgments"]:
        lines.append("CRITICAL — OVERRULED JUDGMENTS DETECTED:")
        for o in audit["overruled_judgments"]:
            lines.append(f"  - {o['case_name']} {o['citation']}: {o['warning']}")
        lines.append("")
    if audit["repealed_citations"]:
        lines.append("REPEALED STATUTES REQUIRING BNS/BNSS/BSA UPDATE:")
        for r in audit["repealed_citations"]:
            lines.append(f"  - {r['cited']} -> {r['replacement']}")
        lines.append("")
    if audit["fabricated_citations"]:
        lines.append("UNVERIFIED / NOT FOUND CITATIONS:")
        for f in audit["fabricated_citations"]:
            lines.append(f"  - {f['raw']} ({f['kind']})")
        lines.append("")
    lines.append("Verified by NyayaAI Citation Firewall. Informational audit only; counsel must verify against official gazettes.")
    return export_draft_pdf(f"NyayaAI Citation Firewall Certificate — {audit['audit_id']}", "\n".join(lines))


def export_fixed_filing_docx(audit: dict[str, Any]) -> bytes:
    return export_draft_docx(f"{audit['title']} (BNS/BNSS Updated)", audit["fixed_text"])


# =============================================================================
# 4. INTERACTIVE KNOWLEDGE GRAPH EXPLORER DATA
# =============================================================================
def get_interactive_kg_data(act_filter: str | None = None, court_filter: str | None = None, min_year: int | None = None) -> dict[str, Any]:
    """Build node/edge payload for the interactive Knowledge Graph Explorer UI."""
    kg = get_default_kg()
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    # Core representative statutory sections
    for sec in list(kg.sections.values())[:45]:
        if act_filter and sec.act_id.upper() != act_filter.upper():
            continue
        nodes.append(
            {
                "id": sec.section_id,
                "label": sec.section_id.replace(":", " "),
                "title": sec.title,
                "kind": "section",
                "act": sec.act_id,
                "status": "REPEALED" if sec.act_id in {"IPC", "CrPC", "IEA"} else "IN_FORCE",
                "year": 2023 if sec.act_id in {"BNS", "BNSS", "BSA", "DPDP"} else 1950,
            }
        )
        seen_ids.add(sec.section_id)

    # Landmark judgments + Overruled precedents
    for p in list_precedent_graph():
        if court_filter and court_filter.lower() not in p["court"].lower():
            continue
        if min_year is not None and p["year"] < min_year:
            continue
        jid = f"CASE:{p['case_name'].split(' v.')[0].strip().upper().replace(' ', '_')}"
        nodes.append(
            {
                "id": jid,
                "label": p["case_name"].split(" v.")[0].strip(),
                "title": f"{p['case_name']} {p['citation']}",
                "kind": "overruled_judgment" if p["status"] == "OVERRULED" else "judgment",
                "court": p["court"],
                "status": p["status"],
                "year": p["year"],
                "warning": p["warning"],
            }
        )
        seen_ids.add(jid)
        aff_id = f"CASE:{p['affecting_case'].split(' v.')[0].strip().upper().replace(' ', '_')}"
        if aff_id not in seen_ids:
            nodes.append(
                {
                    "id": aff_id,
                    "label": p["affecting_case"].split(" v.")[0].strip(),
                    "title": f"{p['affecting_case']} {p['affecting_citation']}",
                    "kind": "judgment",
                    "court": "Supreme Court of India",
                    "status": "GOOD_LAW",
                    "year": 2020,
                    "warning": "Controlling authority",
                }
            )
            seen_ids.add(aff_id)
        edges.append({"source": jid, "target": aff_id, "relation": p["relation"], "notes": p["topic"]})

    for e in kg.edges:
        if e.source_id in seen_ids and e.target_id in seen_ids:
            edges.append({"source": e.source_id, "target": e.target_id, "relation": e.relation, "notes": e.notes})

    return {"node_count": len(nodes), "edge_count": len(edges), "nodes": nodes, "edges": edges}


# =============================================================================
# 5. SECTION 63(4) BSA ELECTRONIC EVIDENCE SCHEDULE CERTIFICATE GENERATOR
# =============================================================================
def generate_bsa63_certificate(fields: dict[str, Any]) -> dict[str, str]:
    """Generate mandatory Section 63(4) BSA 2023 Schedule Certificate with SHA-256 hash."""
    today = date.today().isoformat()
    custodian = fields.get("custodian_name") or "[CUSTODIAN / INFORMANT NAME]"
    designation = fields.get("designation") or "Owner / Lawful Custodian of Device"
    device_desc = fields.get("device_description") or "[Smartphone / Computer Make, Model, Serial/IMEI]"
    filename = fields.get("filename") or "[evidence_file.pdf]"
    file_size = fields.get("file_size_bytes", 0)
    sha256_hash = fields.get("sha256_hash") or "[CLIENT-SIDE SHA-256 HASH]"
    case_title = fields.get("case_title") or "[CASE TITLE / FIR NO. / COURT]"
    expert_name = fields.get("expert_name") or "[DIGITAL FORENSIC EXPERT / SYSTEM ADMINISTRATOR]"

    title = f"CERTIFICATE UNDER SECTION 63(4)(c) BSA, 2023 — {filename}"
    content = f"""THE SCHEDULE — CERTIFICATE UNDER SECTION 63(4)(c) OF THE BHARATIYA SAKSHYA ADHINIYAM, 2023
(Read with Arjun Panditrao Khotkar v. Kailash Kushanrao Gorantyal, (2020) 7 SCC 1)

MATTER / PROCEEDING: {case_title}
DATE OF CERTIFICATE: {today}

PART A — DECLARATION BY PERSON IN LAWFUL CONTROL OF DEVICE
I, {custodian} ({designation}), do hereby solemnly affirm and certify as follows:

1. IDENTIFICATION OF ELECTRONIC RECORD:
   - File Name: {filename}
   - File Size: {file_size} bytes
   - Cryptographic Hash Algorithm: SHA-256
   - Verified SHA-256 Hash Value: {sha256_hash}

2. PARTICULARS OF DEVICE / COMMUNICATION RESOURCE:
   - Device Description: {device_desc}
   - Manner of Production: Produced directly from the above-mentioned computer/communication device in the ordinary course of lawful use.

3. STATUTORY CONDITIONS UNDER SECTION 63(2) BSA, 2023:
   (a) The electronic record was produced during a period over which the device was regularly used to create, store, or process information by a person having lawful control over it;
   (b) Information of the kind contained in the electronic record was regularly fed into the device in the ordinary course of activities;
   (c) Throughout the material part of the said period, the computer/communication device was operating properly, and no malfunction affected the accuracy of its contents;
   (d) The reproduced electronic record accurately reproduces the information contained in the original device.

Signature of Custodian: ________________________
Name: {custodian} | Date: {today}

PART B — EXPERT / TECHNICAL CERTIFICATION (SECTION 63(4) SCHEDULE)
I, {expert_name}, certify that the hash value ({sha256_hash}) of the electronic record '{filename}' was computed using the SHA-256 cryptographic algorithm and verified without alteration.

Signature of Expert: ________________________
Name: {expert_name} | Date: {today}

NOTE: Generated by NyayaAI (hash computed client-side with zero file upload). Review with counsel prior to filing."""

    return {"title": title, "content": content, "sha256_hash": sha256_hash}


# =============================================================================
# 6. AUTOMATED LIMITATION, COURT-FEE & FORUM ROUTER ("WHERE DO I FILE TODAY?")
# =============================================================================
def route_filing_forum(
    dispute_type: str,
    claim_amount_inr: float,
    state: str = "Delhi",
    city: str = "New Delhi",
    cause_of_action_date: str | None = None,
) -> dict[str, Any]:
    """Compute exact pecuniary & territorial Indian forum, statutory deadline, court fee, and filing checklist."""
    dtype = dispute_type.strip().lower()
    amt = max(0.0, float(claim_amount_inr))

    if "consumer" in dtype:
        lim = limitation_period_calculator("consumer_complaint", cause_of_action_date)
        fee = court_fee_estimator(amt, forum="consumer", state=state)
        if amt <= 5_000_000:
            forum = f"District Consumer Disputes Redressal Commission, {city} ({state})"
            statute = "Section 34 & 35, Consumer Protection Act, 2019 (e-Daakhil portal)"
        elif amt <= 20_000_000:
            forum = f"State Consumer Disputes Redressal Commission (SCDRC), {state}"
            statute = "Section 47, Consumer Protection Act, 2019"
        else:
            forum = "National Consumer Disputes Redressal Commission (NCDRC), New Delhi"
            statute = "Section 58, Consumer Protection Act, 2019"
        checklist = [
            "Copy of invoice / purchase receipt / service agreement",
            "Prior legal notice / grievance email to opposite party",
            "Affidavit verifying complaint + Section 63(4) BSA certificate for online orders/chats",
            "Filing via e-Daakhil (edaakhil.nic.in) with prescribed Rule 7 fee",
        ]
    elif "cheque" in dtype or "138" in dtype:
        lim = limitation_period_calculator("cheque_bounce_complaint", cause_of_action_date)
        fee = court_fee_estimator(amt, forum="civil_court", state=state)
        forum = f"Metropolitan Magistrate / Judicial Magistrate First Class (NI Act Court), {city} ({state})"
        statute = "Sections 138 & 142(2), Negotiable Instruments Act, 1881 (where payee's bank branch is situated)"
        checklist = [
            "Original dishonoured cheque + Bank Return Memo with stamp",
            "Written statutory demand notice sent within 30 days of return memo + postal tracking/AD",
            "Proof of expiry of 15-day payment window without payment",
            "Pre-summoning evidence affidavit under Section 145 NI Act",
        ]
    elif "writ" in dtype or "fundamental" in dtype:
        lim = {"matter_type": "writ_petition", "limitation_period": "No fixed statutory bar (Doctrine of Laches applies — file promptly)", "authority": "Article 226 / Article 32 Constitution of India", "is_time_barred": False}
        fee = court_fee_estimator(amt, forum="writ", state=state)
        forum = f"Hon'ble High Court of {state} (Article 226) or Supreme Court of India (Article 32)"
        statute = "Article 226 / Article 32 of the Constitution of India"
        checklist = [
            "Synopsis & List of Dates",
            "Impugned Government Order / Notice challenged",
            "Vakalatnama + Affidavit of Petitioner + Index of Annexures",
            "Advance service copy to Standing Counsel / Government Pleader",
        ]
    elif "insolvency" in dtype or "ibc" in dtype:
        lim = limitation_period_calculator("money_recovery", cause_of_action_date)
        fee = {"forum": f"NCLT Bench ({state})", "estimated_fee_inr": 25000 if amt >= 10_000_000 else 0, "basis": "IBBI Adjudicating Authority Rules (Rs 1 Crore min default threshold)"}
        forum = (
            f"National Company Law Tribunal (NCLT), {state} Bench"
            if amt >= 10_000_000
            else f"Commercial Civil Court, {city} ({state}) — below Rs 1 Crore IBC threshold"
        )
        statute = "Section 7 / Section 9 IBC, 2016 (minimum default Rs 1 Crore)"
        checklist = [
            "Record of Default (NeSL Information Utility) / Loan & Debt documents",
            "Section 8 Demand Notice (for Operational Creditors)",
            "Proposed Interim Resolution Professional (IRP) Form 2 consent",
        ]
    else:
        lim = limitation_period_calculator("breach_of_contract", cause_of_action_date)
        fee = court_fee_estimator(amt, forum="civil_court", state=state)
        forum = (
            f"Commercial Court / High Court Original Side, {city} ({state})"
            if amt >= 300_000 and "commercial" in dtype
            else f"Competent Civil Judge Court, {city} ({state})"
        )
        statute = "Section 9 & 20 CPC, 1908; Commercial Courts Act, 2015 (if commercial dispute >= Rs 3 lakh)"
        checklist = [
            "Signed contract / invoices / ledger statements",
            "Pre-institution mediation certificate under Section 12A Commercial Courts Act (mandatory for commercial suits without urgent interim relief)",
            "Ad-valorem court fee stamp + Vakalatnama + Verification Affidavit",
        ]

    return {
        "dispute_type": dispute_type,
        "claim_amount_inr": amt,
        "location": f"{city}, {state}",
        "recommended_forum": forum,
        "statutory_jurisdiction": statute,
        "limitation": lim,
        "court_fee": fee,
        "filing_checklist": checklist,
    }
