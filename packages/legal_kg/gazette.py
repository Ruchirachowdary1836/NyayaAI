"""Expanded Bare Acts (CPC, Companies Act, IBC, RERA, POSH, NI Act, Arbitration Act) & Gazette Diff Engine."""

from __future__ import annotations

import difflib
from dataclasses import asdict, dataclass
from typing import Any

EXTRA_BARE_ACT_DOCUMENTS: list[dict[str, Any]] = [
    {
        "doc_id": "cpc_9",
        "act": "Code of Civil Procedure, 1908",
        "short_name": "CPC",
        "chapter": "Part I - Suits in General",
        "section": "9",
        "title": "Courts to Try All Civil Suits Unless Barred",
        "jurisdiction": "Union of India",
        "amendment_date": "1908-03-21",
        "doc_type": "statute",
        "year": 1908,
        "text": "Section 9 CPC, 1908: The Courts shall have jurisdiction to try all suits of a civil nature excepting suits of which their cognizance is either expressly or impliedly barred.",
    },
    {
        "doc_id": "cpc_80",
        "act": "Code of Civil Procedure, 1908",
        "short_name": "CPC",
        "chapter": "Part IV - Suits Against Government",
        "section": "80",
        "title": "Notice Before Suit Against Government or Public Officer",
        "jurisdiction": "Union of India",
        "amendment_date": "1976-02-01",
        "doc_type": "statute",
        "year": 1908,
        "text": "Section 80 CPC, 1908: No suit shall be instituted against the Government or a public officer in respect of any act purporting to be done in official capacity until expiration of two months next after notice in writing has been delivered, unless urgent relief is permitted by leave of Court under Section 80(2).",
    },
    {
        "doc_id": "ca_166",
        "act": "Companies Act, 2013",
        "short_name": "Companies Act",
        "chapter": "Chapter XI - Appointment and Qualifications of Directors",
        "section": "166",
        "title": "Duties of Directors",
        "jurisdiction": "Union of India",
        "amendment_date": "2014-04-01",
        "doc_type": "statute",
        "year": 2013,
        "text": "Section 166 Companies Act, 2013: A director of a company shall act in accordance with the articles of the company, act in good faith to promote the objects of the company for the benefit of its members as a whole, exercise due and reasonable care, skill and diligence, avoid conflict of interest, and not achieve undue gain or advantage.",
    },
    {
        "doc_id": "ca_241",
        "act": "Companies Act, 2013",
        "short_name": "Companies Act",
        "chapter": "Chapter XVI - Prevention of Oppression and Mismanagement",
        "section": "241",
        "title": "Application to Tribunal (NCLT) for Relief in Cases of Oppression and Mismanagement",
        "jurisdiction": "Union of India",
        "amendment_date": "2016-06-01",
        "doc_type": "statute",
        "year": 2013,
        "text": "Section 241 Companies Act, 2013: Any eligible member of a company who complains that the affairs of the company have been or are being conducted in a manner prejudicial to public interest or oppressive to any member may apply to the National Company Law Tribunal (NCLT) for relief under Section 242.",
    },
    {
        "doc_id": "ibc_7",
        "act": "Insolvency and Bankruptcy Code, 2016",
        "short_name": "IBC",
        "chapter": "Part II - Corporate Insolvency Resolution Process",
        "section": "7",
        "title": "Initiation of CIRP by Financial Creditor",
        "jurisdiction": "Union of India",
        "amendment_date": "2020-03-24",
        "doc_type": "statute",
        "year": 2016,
        "text": "Section 7 IBC, 2016: A financial creditor either by itself or jointly with other financial creditors may file an application for initiating Corporate Insolvency Resolution Process (CIRP) against a corporate debtor before the Adjudicating Authority (NCLT) when a default of at least Rs 1 crore has occurred.",
    },
    {
        "doc_id": "ibc_14",
        "act": "Insolvency and Bankruptcy Code, 2016",
        "short_name": "IBC",
        "chapter": "Part II - CIRP Moratorium",
        "section": "14",
        "title": "Moratorium",
        "jurisdiction": "Union of India",
        "amendment_date": "2019-12-28",
        "doc_type": "statute",
        "year": 2016,
        "text": "Section 14 IBC, 2016: On the insolvency commencement date, the NCLT shall declare a moratorium prohibiting the institution or continuation of suits or proceedings against the corporate debtor, transferring or disposing of its assets, or foreclosing security interests during CIRP.",
    },
    {
        "doc_id": "rera_18",
        "act": "Real Estate (Regulation and Development) Act, 2016",
        "short_name": "RERA",
        "chapter": "Chapter III - Functions and Duties of Promoter",
        "section": "18",
        "title": "Return of Amount and Compensation for Delayed Possession",
        "jurisdiction": "Union of India",
        "amendment_date": "2017-05-01",
        "doc_type": "statute",
        "year": 2016,
        "text": "Section 18 RERA, 2016: If the promoter fails to complete or give possession of an apartment, plot, or building by the date specified in the agreement for sale, the promoter shall be liable on demand to return the amount received with prescribed interest and compensation, or pay monthly interest for every month of delay until handing over possession.",
    },
    {
        "doc_id": "posh_4",
        "act": "Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013",
        "short_name": "POSH Act",
        "chapter": "Chapter II - Constitution of Internal Complaints Committee",
        "section": "4",
        "title": "Constitution of Internal Complaints Committee (ICC)",
        "jurisdiction": "Union of India",
        "amendment_date": "2013-12-09",
        "doc_type": "statute",
        "year": 2013,
        "text": "Section 4 POSH Act, 2013: Every employer of a workplace employing 10 or more employees must constitute an Internal Complaints Committee (ICC) presided over by a senior woman employee, at least two committed employee members, and one external member from an NGO or legal/social work background, with at least half of total members being women.",
    },
    {
        "doc_id": "ni_138",
        "act": "Negotiable Instruments Act, 1881",
        "short_name": "NI Act",
        "chapter": "Chapter XVII - Penalties in Case of Dishonour of Cheques",
        "section": "138",
        "title": "Dishonour of Cheque for Insufficiency of Funds",
        "jurisdiction": "Union of India",
        "amendment_date": "2018-09-01",
        "doc_type": "statute",
        "year": 1881,
        "text": "Section 138 Negotiable Instruments Act, 1881: Dishonour of a cheque drawn for discharge of a legally enforceable debt due to insufficient funds is an offence punishable with imprisonment up to 2 years or fine up to twice the cheque amount or both. Statutory timeline: present cheque within 3 months, issue written demand notice within 30 days of bank return memo, allow 15 days for drawer to pay, and file criminal complaint within 30 days thereafter under Section 142.",
    },
    {
        "doc_id": "arb_7",
        "act": "Arbitration and Conciliation Act, 1996",
        "short_name": "Arbitration Act",
        "chapter": "Part I - Arbitration Agreement",
        "section": "7",
        "title": "Arbitration Agreement",
        "jurisdiction": "Union of India",
        "amendment_date": "2015-10-23",
        "doc_type": "statute",
        "year": 1996,
        "text": "Section 7 Arbitration and Conciliation Act, 1996: An arbitration agreement must be in writing (including signed contract, exchange of letters, emails, or electronic communication) expressing clear intent of parties to submit present or future disputes to arbitration. Under Section 8, a judicial authority must refer parties to arbitration where a valid arbitration agreement exists.",
    },
]


@dataclass(frozen=True)
class GazetteDiffRecord:
    diff_id: str
    title: str
    old_statute: str
    new_statute: str
    effective_date: str
    old_text: str
    new_text: str
    impact_summary: str
    unified_diff: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_RAW_GAZETTE_PAIRS: tuple[tuple[str, str, str, str, str, str, str, str], ...] = (
    (
        "diff_ipc302_bns103",
        "Murder & Mob Lynching Provision",
        "IPC Section 302 (1860)",
        "BNS Section 103 (2023)",
        "2024-07-01",
        "Whoever commits murder shall be punished with death, or imprisonment for life, and shall also be liable to fine.",
        "103(1): Whoever commits murder shall be punished with death or imprisonment for life, and shall also be liable to fine.\n103(2): When a group of five or more persons acting in concert commits murder on the ground of race, caste or community, sex, place of birth, language, personal belief or any other similar ground, each member shall be punished with death or imprisonment for life, and fine.",
        "Adds explicit sub-section 103(2) criminalizing mob lynching by 5+ persons.",
    ),
    (
        "diff_crpc154_bnss173",
        "FIR, Zero FIR, e-FIR & Preliminary Enquiry",
        "CrPC Section 154 (1973)",
        "BNSS Section 173 (2023)",
        "2024-07-01",
        "Every information relating to the commission of a cognizable offence given orally to an officer in charge of a police station shall be reduced to writing and signed by the informant.",
        "Every information relating to a cognizable offence, irrespective of the area where the offence is committed (Zero FIR), may be given orally or by electronic communication (e-FIR, signed within 3 days). For offences punishable with 3 to 7 years, police may conduct a 14-day preliminary enquiry with prior DSP permission.",
        "Codifies nationwide Zero FIR, electronic e-FIR, and 14-day preliminary inquiry window.",
    ),
    (
        "diff_iea65b_bsa63",
        "Electronic Evidence Admissibility & Hash Certificate",
        "Indian Evidence Act Section 65B (1872/2000)",
        "BSA Section 63 (2023)",
        "2024-07-01",
        "Information contained in an electronic record produced by a computer shall be admissible if accompanied by a certificate under Section 65B(4) identifying the electronic record and describing the manner of production.",
        "Information contained in an electronic record produced by a computer or communication device is admissible when accompanied by a standardized Schedule certificate under Section 63(4) signed by the person in charge AND an expert, explicitly specifying the cryptographic hash value (SHA-256/MD5).",
        "Expands to communication devices, introduces standardized Schedule certificate with mandatory hash value and expert sign-off.",
    ),
    (
        "diff_ita43a_dpdp8_33",
        "Corporate Data Protection Liability",
        "IT Act Section 43A (2008)",
        "DPDP Act Sections 8 & 33 (2023)",
        "2023-08-11",
        "Body corporate negligent in implementing reasonable security practices for sensitive personal data is liable to pay damages by way of compensation to affected persons.",
        "Data Fiduciary must implement reasonable security safeguards (Sec 8(5)), notify Data Protection Board of India and every affected Data Principal upon breach (Sec 8(6)), and faces statutory penalties up to Rs 250 crore under Section 33 & Schedule.",
        "Replaces civil compensation under IT Act 43A with mandatory breach reporting and up to Rs 250 crore DPBI penalties.",
    ),
    (
        "diff_ipc304a_bns106",
        "Death by Negligence & Hit-and-Run",
        "IPC Section 304A (1860)",
        "BNS Section 106 (2023)",
        "2024-07-01",
        "Causing death by any rash or negligent act not amounting to culpable homicide is punishable with imprisonment up to 2 years, or fine, or both.",
        "106(1): Rash or negligent act causing death carries up to 5 years imprisonment and fine (2 years for registered medical practitioners).\n106(2): Causing death by rash/negligent driving and escaping without reporting to Police/Magistrate (hit-and-run) carries up to 10 years imprisonment and fine.",
        "Raises general negligence penalty from 2 to 5 years, carves out medical practitioner cap, and adds 10-year hit-and-run offence.",
    ),
)


def list_gazette_diffs() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for diff_id, title, old_s, new_s, eff, old_t, new_t, impact in _RAW_GAZETTE_PAIRS:
        u_diff = list(
            difflib.unified_diff(
                old_t.splitlines(),
                new_t.splitlines(),
                fromfile=old_s,
                tofile=new_s,
                lineterm="",
            )
        )
        records.append(
            GazetteDiffRecord(
                diff_id=diff_id,
                title=title,
                old_statute=old_s,
                new_statute=new_s,
                effective_date=eff,
                old_text=old_t,
                new_text=new_t,
                impact_summary=impact,
                unified_diff=u_diff,
            ).to_dict()
        )
    return records
