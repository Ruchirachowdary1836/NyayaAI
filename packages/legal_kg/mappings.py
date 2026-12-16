"""Bidirectional statutory mappings for India's 2023 Criminal Law Reforms.

Covers:
- Indian Penal Code, 1860 (IPC) <-> Bharatiya Nyaya Sanhita, 2023 (BNS)
- Code of Criminal Procedure, 1973 (CrPC) <-> Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)
- Indian Evidence Act, 1872 (IEA) <-> Bharatiya Sakshya Adhiniyam, 2023 (BSA)

Effective date of BNS, BNSS, and BSA: 1 July 2024.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class LawMapping:
    old_act: str
    old_section: str
    new_act: str
    new_section: str
    subject: str
    summary: str
    key_changes: str
    effective_date: str = "2024-07-01"

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


IPC_TO_BNS: tuple[LawMapping, ...] = (
    LawMapping(
        "IPC", "34", "BNS", "3(5)",
        "Common Intention",
        "Acts done by several persons in furtherance of common intention.",
        "Consolidated under general explanations in Section 3(5) BNS; substantive principle unchanged.",
    ),
    LawMapping(
        "IPC", "120B", "BNS", "61(2)",
        "Punishment of Criminal Conspiracy",
        "Criminal conspiracy to commit an offence punishable with death, life imprisonment, or rigorous imprisonment >= 2 years.",
        "Renumbered under Chapter IV (Abetment, Criminal Conspiracy and Attempt) as Section 61 BNS.",
    ),
    LawMapping(
        "IPC", "124A", "BNS", "152",
        "Acts Endangering Sovereignty, Unity and Integrity of India",
        "Exciting secession, armed rebellion, subversive activities, or separatist feelings endangering sovereignty/unity of India.",
        "Replaces colonial sedition (IPC 124A); removes 'disaffection towards government' and adds explicit electronic/financial means.",
    ),
    LawMapping(
        "IPC", "141", "BNS", "189(1)",
        "Unlawful Assembly",
        "Assembly of five or more persons with a common unlawful object.",
        "Moved to Chapter XI (Offences against Public Tranquillity) as Section 189 BNS.",
    ),
    LawMapping(
        "IPC", "147", "BNS", "191(2)",
        "Punishment for Rioting",
        "Force or violence used by an unlawful assembly or any member thereof.",
        "Consolidated into Section 191 BNS.",
    ),
    LawMapping(
        "IPC", "268", "BNS", "270",
        "Public Nuisance",
        "Act or illegal omission causing common injury, danger, or annoyance to the public.",
        "Renumbered as Section 270 BNS.",
    ),
    LawMapping(
        "IPC", "294", "BNS", "296",
        "Obscene Acts and Songs",
        "Doing any obscene act in any public place or singing/reciting obscene words causing annoyance.",
        "Renumbered as Section 296 BNS.",
    ),
    LawMapping(
        "IPC", "302", "BNS", "103",
        "Punishment for Murder",
        "Punishment for murder: death or imprisonment for life, and fine.",
        "Section 103(1) retains murder punishment; Section 103(2) introduces specific provision for mob lynching (group of 5+ persons on grounds of race, caste, community, sex, place of birth, language, personal belief).",
    ),
    LawMapping(
        "IPC", "304", "BNS", "105",
        "Culpable Homicide Not Amounting to Murder",
        "Punishment for culpable homicide not amounting to murder.",
        "Minimum sentence raised to 5 years (up to 10 years or life) under Section 105 BNS.",
    ),
    LawMapping(
        "IPC", "304A", "BNS", "106",
        "Causing Death by Negligence",
        "Causing death of any person by rash or negligent act not amounting to culpable homicide.",
        "Section 106(1) raises imprisonment up to 5 years (2 years for registered medical practitioners); Section 106(2) adds hit-and-run offence up to 10 years if offender escapes without reporting.",
    ),
    LawMapping(
        "IPC", "304B", "BNS", "80",
        "Dowry Death",
        "Death of a woman caused by burns/bodily injury within 7 years of marriage following dowry cruelty.",
        "Moved to Chapter V (Offences against Woman and Child) as Section 80 BNS; 7 years to life imprisonment retained.",
    ),
    LawMapping(
        "IPC", "306", "BNS", "108",
        "Abetment of Suicide",
        "Abetting the commission of suicide, punishable up to 10 years and fine.",
        "Renumbered as Section 108 BNS.",
    ),
    LawMapping(
        "IPC", "307", "BNS", "109",
        "Attempt to Murder",
        "Act done with intention or knowledge that if it caused death it would be murder.",
        "Renumbered as Section 109 BNS; life-convict hurt clause retained.",
    ),
    LawMapping(
        "IPC", "323", "BNS", "115(2)",
        "Voluntarily Causing Hurt",
        "Punishment for voluntarily causing hurt (up to 1 year or fine up to Rs 10,000, or both).",
        "Fine increased from Rs 1,000 to Rs 10,000 under Section 115(2) BNS.",
    ),
    LawMapping(
        "IPC", "325", "BNS", "117(2)",
        "Voluntarily Causing Grievous Hurt",
        "Punishment for voluntarily causing grievous hurt (up to 7 years and fine).",
        "Section 117(3)-(4) adds aggravated punishment for permanent disability or persistent vegetative state and group attacks.",
    ),
    LawMapping(
        "IPC", "341", "BNS", "126(2)",
        "Wrongful Restraint",
        "Voluntarily obstructing any person from proceeding in a direction they have a right to proceed.",
        "Fine increased to Rs 5,000 under Section 126(2) BNS.",
    ),
    LawMapping(
        "IPC", "342", "BNS", "127(2)",
        "Wrongful Confinement",
        "Wrongfully restraining any person to prevent them from proceeding beyond certain circumscribing limits.",
        "Fine increased to Rs 5,000 under Section 127(2) BNS.",
    ),
    LawMapping(
        "IPC", "354", "BNS", "74",
        "Assault or Criminal Force to Woman with Intent to Outrage Modesty",
        "Assault or criminal force to a woman intending or knowing it likely to outrage her modesty (1 to 5 years).",
        "Moved to Chapter V as Section 74 BNS.",
    ),
    LawMapping(
        "IPC", "354A", "BNS", "75",
        "Sexual Harassment",
        "Physical contact/advances, demand for sexual favours, showing pornography against will, or sexually coloured remarks.",
        "Renumbered as Section 75 BNS.",
    ),
    LawMapping(
        "IPC", "354D", "BNS", "78",
        "Stalking",
        "Following a woman repeatedly or monitoring her electronic communication despite clear disinterest.",
        "Renumbered as Section 78 BNS.",
    ),
    LawMapping(
        "IPC", "363", "BNS", "137(2)",
        "Kidnapping",
        "Punishment for kidnapping from India or from lawful guardianship (up to 7 years and fine).",
        "Consolidated under Section 137 BNS; gender-neutral minor threshold of 18 years.",
    ),
    LawMapping(
        "IPC", "376", "BNS", "64",
        "Punishment for Rape",
        "Rigorous imprisonment of not less than 10 years, extendable to life, and fine.",
        "Renumbered as Section 64 BNS; Section 69 introduces separate offence of sexual intercourse by deceitful means / false promise of marriage.",
    ),
    LawMapping(
        "IPC", "379", "BNS", "303(2)",
        "Punishment for Theft",
        "Dishonestly taking movable property out of possession without consent (up to 3 years or fine or both).",
        "Introduces community service for first-time theft of property valued below Rs 5,000 upon return/restoration; repeat offenders face mandatory 1-5 years.",
    ),
    LawMapping(
        "IPC", "384", "BNS", "308(2)",
        "Extortion",
        "Intentionally putting any person in fear of injury to dishonestly induce delivery of property.",
        "Maximum punishment increased from 3 years to 7 years under Section 308(2) BNS.",
    ),
    LawMapping(
        "IPC", "392", "BNS", "309(4)",
        "Robbery",
        "Theft or extortion accompanied by imminent fear of death, hurt, or wrongful restraint.",
        "Consolidated under Section 309 BNS.",
    ),
    LawMapping(
        "IPC", "395", "BNS", "310(2)",
        "Dacoity",
        "Robbery conjointly committed or attempted by five or more persons.",
        "Consolidated under Section 310 BNS.",
    ),
    LawMapping(
        "IPC", "403", "BNS", "314",
        "Dishonest Misappropriation of Property",
        "Dishonestly misappropriating or converting movable property to one's own use.",
        "Minimum 6 months imprisonment added (6 months to 2 years and fine) under Section 314 BNS.",
    ),
    LawMapping(
        "IPC", "406", "BNS", "316(2)",
        "Criminal Breach of Trust",
        "Dishonest misappropriation or disposal of property entrusted to a person.",
        "Maximum imprisonment raised from 3 years to 5 years under Section 316(2) BNS.",
    ),
    LawMapping(
        "IPC", "411", "BNS", "317(2)",
        "Dishonestly Receiving Stolen Property",
        "Dishonestly receiving or retaining stolen property knowing or having reason to believe it is stolen.",
        "Renumbered as Section 317(2) BNS.",
    ),
    LawMapping(
        "IPC", "420", "BNS", "318(4)",
        "Cheating and Dishonestly Inducing Delivery of Property",
        "Cheating and thereby dishonestly inducing delivery of property or alteration/destruction of valuable security (up to 7 years and fine).",
        "Consolidated with general cheating in Section 318 BNS; Section 318(4) corresponds directly to IPC 420.",
    ),
    LawMapping(
        "IPC", "426", "BNS", "324(2)",
        "Mischief",
        "Causing wrongful loss or damage to the public or any person by destroying/diminishing property.",
        "Maximum punishment raised from 3 months to 6 months; tiered fines for loss >= Rs 20,000 and >= Rs 1,00,000.",
    ),
    LawMapping(
        "IPC", "447", "BNS", "329(3)",
        "Criminal Trespass",
        "Entering property in possession of another with intent to commit an offence or intimidate/insult/annoy.",
        "Fine increased to Rs 5,000 under Section 329(3) BNS.",
    ),
    LawMapping(
        "IPC", "448", "BNS", "329(4)",
        "House-Trespass",
        "Criminal trespass by entering or remaining in any building/tent/vessel used as human dwelling.",
        "Fine increased to Rs 5,000 under Section 329(4) BNS.",
    ),
    LawMapping(
        "IPC", "465", "BNS", "336(2)",
        "Forgery",
        "Making a false document or electronic record with intent to cause damage or support a claim.",
        "Consolidated under Section 336 BNS.",
    ),
    LawMapping(
        "IPC", "494", "BNS", "82(1)",
        "Bigamy (Marrying Again During Lifetime of Husband or Wife)",
        "Marrying during the lifetime of a spouse where such marriage is void (up to 7 years and fine).",
        "Renumbered as Section 82(1) BNS.",
    ),
    LawMapping(
        "IPC", "498A", "BNS", "85",
        "Cruelty by Husband or Relatives of Husband",
        "Subjecting a married woman to cruelty by husband or his relatives (up to 3 years and fine).",
        "Split into Section 85 (offence and punishment) and Section 86 (definition of cruelty) BNS.",
    ),
    LawMapping(
        "IPC", "499", "BNS", "356(1)",
        "Defamation (Definition)",
        "Making or publishing any imputation concerning any person intending to harm reputation.",
        "Consolidated with punishment in Section 356 BNS.",
    ),
    LawMapping(
        "IPC", "500", "BNS", "356(2)",
        "Punishment for Defamation",
        "Simple imprisonment up to 2 years, or fine, or both, or community service.",
        "Adds community service as an alternative punishment under Section 356(2) BNS.",
    ),
    LawMapping(
        "IPC", "506", "BNS", "351(2)",
        "Criminal Intimidation",
        "Threatening another with injury to person, reputation, or property with intent to cause alarm.",
        "Section 351(2) covers general criminal intimidation; Section 351(3) covers threat to cause death/grievous hurt (up to 7 years).",
    ),
    LawMapping(
        "IPC", "New", "BNS", "111",
        "Organised Crime",
        "Continuing unlawful activity by a syndicate (kidnapping, extortion, contract killing, cybercrime, trafficking).",
        "Newly introduced in BNS 2023; previously governed only by state statutes like MCOCA.",
    ),
    LawMapping(
        "IPC", "New", "BNS", "113",
        "Terrorist Act",
        "Act intending to threaten unity, integrity, sovereignty, security, or economic security of India.",
        "Newly introduced in BNS 2023 alongside UAPA; requires SP-level authorization to choose BNS vs UAPA.",
    ),
    LawMapping(
        "IPC", "New", "BNS", "304",
        "Snatching",
        "Sudden, quick, or forcible seizure of movable property from a person (up to 3 years and fine).",
        "Newly carved out distinct offence from theft/robbery under Section 304 BNS.",
    ),
)

CRPC_TO_BNSS: tuple[LawMapping, ...] = (
    LawMapping(
        "CrPC", "41", "BNSS", "35(1)",
        "When Police May Arrest Without Warrant",
        "Conditions under which a police officer may arrest without warrant for cognizable offences.",
        "Consolidated with notice of appearance (old 41A) into Section 35 BNSS; adds prior DSP permission for arresting infirm/over-60 persons in offences < 3 years.",
    ),
    LawMapping(
        "CrPC", "41A", "BNSS", "35(3)",
        "Notice of Appearance Before Police Officer",
        "Issuing notice of appearance where arrest is not required under Section 35(1) BNSS.",
        "Merged into Section 35(3)-(6) BNSS (codifying Arnesh Kumar guidelines).",
    ),
    LawMapping(
        "CrPC", "93", "BNSS", "96",
        "When Search-Warrant May Be Issued",
        "Court power to issue search warrants for documents or things.",
        "Renumbered as Section 96 BNSS; Section 105 BNSS mandates audio-video recording of searches and seizures.",
    ),
    LawMapping(
        "CrPC", "125", "BNSS", "144",
        "Order for Maintenance of Wives, Children and Parents",
        "Magistrate order for monthly allowance for maintenance of neglected wife, children, or parents.",
        "Renumbered as Section 144 BNSS; substantive provisions retained.",
    ),
    LawMapping(
        "CrPC", "133", "BNSS", "152",
        "Conditional Order for Removal of Nuisance",
        "Executive Magistrate order to remove unlawful obstruction or public nuisance.",
        "Renumbered as Section 152 BNSS.",
    ),
    LawMapping(
        "CrPC", "144", "BNSS", "163",
        "Power to Issue Order in Urgent Cases of Nuisance or Apprehended Danger",
        "Preventive prohibitory orders by District/Sub-divisional/Executive Magistrate.",
        "Renumbered as Section 163 BNSS.",
    ),
    LawMapping(
        "CrPC", "154", "BNSS", "173",
        "Information in Cognizable Cases (FIR / Zero FIR / e-FIR)",
        "Recording First Information Report in cognizable offences.",
        "Explicitly codifies Zero FIR (irrespective of jurisdiction) and electronic FIR (e-FIR, to be signed within 3 days); allows 14-day preliminary inquiry for 3-7 year offences.",
    ),
    LawMapping(
        "CrPC", "156", "BNSS", "175",
        "Police Officer's Power to Investigate Cognizable Case",
        "Power to investigate without Magistrate order and Magistrate's power under 175(3) to order investigation.",
        "Section 175(3) requires prior application to SP under 173(4) and affidavit before Magistrate directs FIR registration.",
    ),
    LawMapping(
        "CrPC", "161", "BNSS", "180",
        "Examination of Witnesses by Police",
        "Oral examination of persons acquainted with facts of the case.",
        "Allows audio-video electronic recording of witness statements under Section 180(3) BNSS.",
    ),
    LawMapping(
        "CrPC", "164", "BNSS", "183",
        "Recording of Confessions and Statements",
        "Recording of confessions and statements before a Judicial Magistrate.",
        "Mandates Magistrate recording for offences punishable with >= 10 years, life, or death; woman Magistrate preferred for offences against women.",
    ),
    LawMapping(
        "CrPC", "167", "BNSS", "187",
        "Procedure When Investigation Cannot Be Completed in 24 Hours (Remand & Default Bail)",
        "Judicial/police custody remand and statutory default bail (60/90 days).",
        "Permits up to 15 days police custody in whole or in parts during the first 40 days (of 60-day) or 60 days (of 90-day) detention period.",
    ),
    LawMapping(
        "CrPC", "173", "BNSS", "193",
        "Report of Police Officer on Completion of Investigation (Chargesheet)",
        "Filing final report/chargesheet and supplying copies to accused.",
        "Mandates electronic forwarding of chargesheet and progress updates to informant/victim within 90 days.",
    ),
    LawMapping(
        "CrPC", "190", "BNSS", "210",
        "Cognizance of Offences by Magistrates",
        "Taking cognizance upon complaint, police report, or information.",
        "Renumbered as Section 210 BNSS; includes electronic complaints.",
    ),
    LawMapping(
        "CrPC", "227", "BNSS", "250",
        "Discharge (Sessions Trial)",
        "Discharging accused if no sufficient ground for proceeding.",
        "Adds 60-day window for accused to prefer discharge application from date of committal.",
    ),
    LawMapping(
        "CrPC", "228", "BNSS", "251",
        "Framing of Charge",
        "Framing written charge in Sessions trial.",
        "Requires framing of charge within 60 days from first hearing on charge.",
    ),
    LawMapping(
        "CrPC", "265A", "BNSS", "289",
        "Plea Bargaining",
        "Application for plea bargaining in eligible offences (up to 7 years).",
        "Adds 30-day window from framing of charge to file plea bargaining application (Section 290 BNSS).",
    ),
    LawMapping(
        "CrPC", "436", "BNSS", "478",
        "In What Cases Bail to Be Taken (Bailable Offences)",
        "Right to bail in bailable offences.",
        "Renumbered as Section 478 BNSS; Section 479 adds 1/3rd maximum sentence release for first-time undertrials.",
    ),
    LawMapping(
        "CrPC", "437", "BNSS", "480",
        "When Bail May Be Taken in Case of Non-Bailable Offence",
        "Magistrate power to grant bail in non-bailable offences.",
        "Renumbered as Section 480 BNSS; clarifies police/witness identification alone does not bar bail.",
    ),
    LawMapping(
        "CrPC", "438", "BNSS", "482",
        "Direction for Grant of Bail to Person Apprehending Arrest (Anticipatory Bail)",
        "High Court or Sessions Court power to grant pre-arrest anticipatory bail.",
        "Renumbered as Section 482 BNSS; streamlines factors and omits mandatory presence requirement at final hearing unless ordered.",
    ),
    LawMapping(
        "CrPC", "439", "BNSS", "483",
        "Special Powers of High Court or Court of Session Regarding Bail",
        "Regular bail and cancellation of bail by High Court or Sessions Court.",
        "Renumbered as Section 483 BNSS.",
    ),
    LawMapping(
        "CrPC", "482", "BNSS", "528",
        "Saving of Inherent Powers of High Court",
        "Inherent power of the High Court to prevent abuse of process of any Court or secure ends of justice (including quashing FIRs).",
        "Renumbered as Section 528 BNSS; text remains substantively identical.",
    ),
)

IEA_TO_BSA: tuple[LawMapping, ...] = (
    LawMapping(
        "IEA", "17", "BSA", "15",
        "Admission Defined",
        "Statement (oral, documentary, or electronic) suggesting any inference as to a fact in issue or relevant fact.",
        "Renumbered as Section 15 BSA.",
    ),
    LawMapping(
        "IEA", "25", "BSA", "23(1)",
        "Confession to Police Officer Not to Be Proved",
        "No confession made to a police officer shall be proved against a person accused of any offence.",
        "Consolidated with old Sections 26 and 27 into Section 23 BSA.",
    ),
    LawMapping(
        "IEA", "27", "BSA", "23(2) Proviso",
        "How Much of Information Received from Accused May Be Proved (Discovery Statement)",
        "Information distinctly relating to a fact discovered in consequence of information from accused in police custody.",
        "Retained as the Proviso to Section 23(2) BSA.",
    ),
    LawMapping(
        "IEA", "32(1)", "BSA", "26(a)",
        "Dying Declaration",
        "Statement by a person who is dead as to the cause of death or circumstances of transaction resulting in death.",
        "Renumbered as Section 26(a) BSA.",
    ),
    LawMapping(
        "IEA", "45", "BSA", "39(1)",
        "Opinions of Experts",
        "Relevancy of opinions of persons specially skilled in foreign law, science, art, handwriting, finger impressions, or any other field.",
        "Expanded to 'any other field' and integrates digital/electronic evidence examiners (Section 39(2) BSA).",
    ),
    LawMapping(
        "IEA", "62", "BSA", "57",
        "Primary Evidence",
        "Document itself produced for inspection of the Court.",
        "Adds four new Explanations recognizing electronic/digital records stored across multiple files, video recordings, and automated server storage as primary evidence.",
    ),
    LawMapping(
        "IEA", "63", "BSA", "58",
        "Secondary Evidence",
        "Certified copies, mechanical copies, counterparts, and oral accounts of contents.",
        "Expanded to include oral and written admissions and testimony of skilled examiners.",
    ),
    LawMapping(
        "IEA", "65B", "BSA", "63",
        "Admissibility of Electronic Records",
        "Conditions and mandatory certificate for admissibility of electronic/digital records (including hash value).",
        "Replaced by Section 63 BSA with a standardized Schedule certificate requiring device details, hash value (SHA-256/MD5), and expert certification where applicable.",
    ),
    LawMapping(
        "IEA", "101", "BSA", "104",
        "Burden of Proof",
        "Whoever desires any Court to give judgment as to any legal right or liability must prove those facts.",
        "Renumbered as Section 104 BSA.",
    ),
    LawMapping(
        "IEA", "113B", "BSA", "118",
        "Presumption as to Dowry Death",
        "Court shall presume dowry death where woman was subjected to cruelty/harassment soon before death.",
        "Renumbered as Section 118 BSA.",
    ),
    LawMapping(
        "IEA", "115", "BSA", "121",
        "Estoppel",
        "Bar on denying truth of a representation intentionally acted upon by another.",
        "Renumbered as Section 121 BSA.",
    ),
    LawMapping(
        "IEA", "126", "BSA", "132",
        "Professional Communications (Attorney-Client Privilege)",
        "Advocate shall not disclose communications made in the course of professional employment without client's express consent.",
        "Renumbered as Section 132 BSA; updates 'barrister/pleader/vakil' to 'advocate'.",
    ),
    LawMapping(
        "IEA", "154", "BSA", "157",
        "Question by Party to His Own Witness (Hostile Witness)",
        "Court discretion to permit cross-examination of a party's own witness.",
        "Renumbered as Section 157 BSA.",
    ),
)

ALL_MAPPINGS: tuple[LawMapping, ...] = IPC_TO_BNS + CRPC_TO_BNSS + IEA_TO_BSA

_ACT_ALIASES: dict[str, str] = {
    "ipc": "IPC",
    "indian penal code": "IPC",
    "indian penal code 1860": "IPC",
    "bns": "BNS",
    "bharatiya nyaya sanhita": "BNS",
    "bharatiya nyaya sanhita 2023": "BNS",
    "crpc": "CrPC",
    "cr.p.c": "CrPC",
    "cr.p.c.": "CrPC",
    "code of criminal procedure": "CrPC",
    "bnss": "BNSS",
    "bharatiya nagarik suraksha sanhita": "BNSS",
    "iea": "IEA",
    "evidence act": "IEA",
    "indian evidence act": "IEA",
    "bsa": "BSA",
    "bharatiya sakshya adhiniyam": "BSA",
}


def normalize_act(act: str) -> str:
    cleaned = re.sub(r"[^a-z0-9.\s]", " ", act.lower()).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return _ACT_ALIASES.get(cleaned, act.strip().upper())


def _normalize_section(section: str) -> str:
    s = re.sub(r"(?i)^(?:section|sec\.?|s\.?)\s*", "", section.strip())
    return s.strip().upper()


def convert_law(act: str, section: str) -> list[LawMapping]:
    """Bidirectional conversion: IPC<->BNS, CrPC<->BNSS, IEA<->BSA."""
    norm_act = normalize_act(act)
    norm_sec = _normalize_section(section)
    exact: list[LawMapping] = []
    prefix_matches: list[LawMapping] = []

    for m in ALL_MAPPINGS:
        old_sec = m.old_section.upper()
        new_sec = m.new_section.upper()
        if m.old_act.upper() == norm_act.upper():
            if old_sec == norm_sec:
                exact.append(m)
            elif old_sec.startswith(norm_sec + "(") or norm_sec.startswith(old_sec + "("):
                prefix_matches.append(m)
        elif m.new_act.upper() == norm_act.upper():
            if new_sec == norm_sec:
                exact.append(m)
            elif new_sec.startswith(norm_sec + "(") or norm_sec.startswith(new_sec + "("):
                prefix_matches.append(m)

    return exact if exact else prefix_matches


def search_mappings(query: str, act_filter: str | None = None) -> list[LawMapping]:
    """Search mappings by section number, subject, summary, or free-text query."""
    q = query.strip()
    if not q:
        return list_mappings(act_filter)

    # Check if query looks like "<ACT> <SECTION>" or "Section <SECTION> <ACT>"
    m1 = re.search(
        r"(?i)\b(IPC|BNS|CrPC|Cr\.P\.C\.?|BNSS|IEA|BSA)\s*(?:section|sec\.?|s\.?)?\s*(\d+[A-Za-z]?(?:\(\d+\))?)",
        q,
    )
    m2 = re.search(
        r"(?i)(?:section|sec\.?|s\.?)\s*(\d+[A-Za-z]?(?:\(\d+\))?)\s*(?:of\s+(?:the\s+)?)?(IPC|BNS|CrPC|Cr\.P\.C\.?|BNSS|IEA|BSA)\b",
        q,
    )
    if m1:
        hits = convert_law(m1.group(1), m1.group(2))
        if hits:
            return hits
    if m2:
        hits = convert_law(m2.group(2), m2.group(1))
        if hits:
            return hits

    tokens = [t.lower() for t in re.findall(r"[A-Za-z0-9]+", q) if len(t) > 1]
    norm_filter = normalize_act(act_filter) if act_filter else None
    scored: list[tuple[int, LawMapping]] = []
    for mapping in ALL_MAPPINGS:
        if norm_filter and norm_filter.upper() not in {
            mapping.old_act.upper(),
            mapping.new_act.upper(),
        }:
            continue
        haystack = " ".join(
            [
                mapping.old_act,
                mapping.old_section,
                mapping.new_act,
                mapping.new_section,
                mapping.subject,
                mapping.summary,
                mapping.key_changes,
            ]
        ).lower()
        score = sum(2 if tok in mapping.subject.lower() else 1 for tok in tokens if tok in haystack)
        if score > 0:
            scored.append((score, mapping))
    scored.sort(key=lambda item: (-item[0], item[1].old_act, item[1].old_section))
    return [m for _, m in scored]


def list_mappings(act_filter: str | None = None) -> list[LawMapping]:
    if not act_filter:
        return list(ALL_MAPPINGS)
    norm = normalize_act(act_filter).upper()
    return [m for m in ALL_MAPPINGS if norm in {m.old_act.upper(), m.new_act.upper()}]
