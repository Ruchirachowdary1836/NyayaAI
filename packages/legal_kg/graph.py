"""Legal Knowledge Graph: Acts, Sections, Amendments, Judgments, and Citation/Supersession Edges.

Provides both SQLAlchemy Core table definitions (for Postgres/SQLite persistence)
and a fast in-memory graph engine seeded with Indian statutes, 2023 criminal law
supersessions, and landmark Supreme Court / High Court judgments.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from functools import lru_cache
from typing import Any

from sqlalchemy import Column, ForeignKey, Index, Integer, MetaData, String, Table, Text

from packages.legal_kg.mappings import ALL_MAPPINGS

kg_metadata = MetaData()

kg_acts = Table(
    "kg_acts",
    kg_metadata,
    Column("act_id", String(64), primary_key=True),
    Column("short_name", String(32), nullable=False, unique=True),
    Column("full_title", String(255), nullable=False),
    Column("year", Integer, nullable=False),
    Column("jurisdiction", String(64), nullable=False, default="Union of India"),
    Column("status", String(32), nullable=False, default="in_force"),
)

kg_sections = Table(
    "kg_sections",
    kg_metadata,
    Column("section_id", String(96), primary_key=True),
    Column("act_id", String(64), ForeignKey("kg_acts.act_id"), nullable=False),
    Column("section_number", String(32), nullable=False),
    Column("chapter", String(128)),
    Column("title", String(255), nullable=False),
    Column("summary", Text),
    Column("amendment_date", String(32)),
    Index("ix_kg_sections_act_num", "act_id", "section_number"),
)

kg_amendments = Table(
    "kg_amendments",
    kg_metadata,
    Column("amendment_id", String(64), primary_key=True),
    Column("act_id", String(64), ForeignKey("kg_acts.act_id"), nullable=False),
    Column("title", String(255), nullable=False),
    Column("effective_date", String(32), nullable=False),
    Column("summary", Text),
)

kg_judgments = Table(
    "kg_judgments",
    kg_metadata,
    Column("judgment_id", String(96), primary_key=True),
    Column("case_name", String(255), nullable=False),
    Column("citation", String(128), nullable=False),
    Column("court", String(128), nullable=False),
    Column("year", Integer, nullable=False),
    Column("holding", Text, nullable=False),
)

kg_edges = Table(
    "kg_edges",
    kg_metadata,
    Column("edge_id", String(128), primary_key=True),
    Column("source_id", String(96), nullable=False),
    Column("target_id", String(96), nullable=False),
    Column("relation", String(32), nullable=False),  # CITES, SUPERSEDES, AMENDS
    Column("notes", Text),
    Index("ix_kg_edges_source", "source_id"),
    Index("ix_kg_edges_target", "target_id"),
)


@dataclass(frozen=True)
class ActNode:
    act_id: str
    short_name: str
    full_title: str
    year: int
    jurisdiction: str = "Union of India"
    status: str = "in_force"


@dataclass(frozen=True)
class SectionNode:
    section_id: str
    act_id: str
    section_number: str
    title: str
    chapter: str = ""
    summary: str = ""
    amendment_date: str = ""


@dataclass(frozen=True)
class AmendmentNode:
    amendment_id: str
    act_id: str
    title: str
    effective_date: str
    summary: str


@dataclass(frozen=True)
class JudgmentNode:
    judgment_id: str
    case_name: str
    citation: str
    court: str
    year: int
    holding: str


@dataclass(frozen=True)
class Edge:
    source_id: str
    target_id: str
    relation: str  # "SUPERSEDES", "CITES", "AMENDS"
    notes: str = ""


@dataclass
class LegalKnowledgeGraph:
    acts: dict[str, ActNode] = field(default_factory=dict)
    sections: dict[str, SectionNode] = field(default_factory=dict)
    amendments: dict[str, AmendmentNode] = field(default_factory=dict)
    judgments: dict[str, JudgmentNode] = field(default_factory=dict)
    edges: list[Edge] = field(default_factory=list)

    def add_act(self, node: ActNode) -> None:
        self.acts[node.act_id] = node

    def add_section(self, node: SectionNode) -> None:
        self.sections[node.section_id] = node

    def add_amendment(self, node: AmendmentNode) -> None:
        self.amendments[node.amendment_id] = node

    def add_judgment(self, node: JudgmentNode) -> None:
        self.judgments[node.judgment_id] = node

    def add_edge(self, edge: Edge) -> None:
        self.edges.append(edge)

    def get_superseding_sections(self, section_id: str) -> list[dict[str, Any]]:
        results = []
        for edge in self.edges:
            if edge.relation == "SUPERSEDES" and edge.target_id.upper() == section_id.upper():
                sec = self.sections.get(edge.source_id)
                results.append(
                    {
                        "new_section_id": edge.source_id,
                        "old_section_id": edge.target_id,
                        "title": sec.title if sec else "",
                        "notes": edge.notes,
                    }
                )
        return results

    def get_judgments_citing_section(self, section_id: str) -> list[JudgmentNode]:
        target = section_id.upper()
        citing_ids = {
            e.source_id for e in self.edges if e.relation == "CITES" and e.target_id.upper() == target
        }
        return [self.judgments[jid] for jid in citing_ids if jid in self.judgments]

    def get_sections_cited_by_judgment(self, judgment_id: str) -> list[SectionNode]:
        cited_ids = {
            e.target_id for e in self.edges if e.relation == "CITES" and e.source_id == judgment_id
        }
        return [self.sections[sid] for sid in cited_ids if sid in self.sections]

    def section_exists(self, act_short: str, section_number: str) -> bool:
        key = f"{act_short.upper()}:{section_number.upper()}"
        if key in self.sections:
            return True
        # Match base section when subsection is queried (e.g., BNS:103(1) -> BNS:103)
        base = section_number.upper().split("(")[0]
        return f"{act_short.upper()}:{base}" in self.sections

    def stats(self) -> dict[str, int]:
        return {
            "acts": len(self.acts),
            "sections": len(self.sections),
            "amendments": len(self.amendments),
            "judgments": len(self.judgments),
            "edges": len(self.edges),
        }

    def export_subgraph(self, act_short: str | None = None) -> dict[str, Any]:
        acts = [asdict(a) for a in self.acts.values() if not act_short or a.short_name.upper() == act_short.upper()]
        act_ids = {a["act_id"] for a in acts}
        sections = [asdict(s) for s in self.sections.values() if not act_short or s.act_id in act_ids]
        sec_ids = {s["section_id"] for s in sections}
        edges = [
            asdict(e)
            for e in self.edges
            if not act_short or e.source_id in sec_ids or e.target_id in sec_ids
        ]
        return {"acts": acts, "sections": sections, "edges": edges, "stats": self.stats()}


@lru_cache(maxsize=1)
def get_default_kg() -> LegalKnowledgeGraph:
    kg = LegalKnowledgeGraph()

    acts = [
        ActNode("BNS", "BNS", "Bharatiya Nyaya Sanhita, 2023", 2023, "Union of India", "in_force"),
        ActNode("BNSS", "BNSS", "Bharatiya Nagarik Suraksha Sanhita, 2023", 2023, "Union of India", "in_force"),
        ActNode("BSA", "BSA", "Bharatiya Sakshya Adhiniyam, 2023", 2023, "Union of India", "in_force"),
        ActNode("IPC", "IPC", "Indian Penal Code, 1860", 1860, "Union of India", "repealed_by_bns"),
        ActNode("CrPC", "CrPC", "Code of Criminal Procedure, 1973", 1973, "Union of India", "repealed_by_bnss"),
        ActNode("IEA", "IEA", "Indian Evidence Act, 1872", 1872, "Union of India", "repealed_by_bsa"),
        ActNode("COI", "Constitution", "Constitution of India, 1950", 1950, "Union of India", "in_force"),
        ActNode("ICA", "ICA", "Indian Contract Act, 1872", 1872, "Union of India", "in_force"),
        ActNode("ITA", "IT Act", "Information Technology Act, 2000", 2000, "Union of India", "in_force"),
        ActNode("DPDP", "DPDP Act", "Digital Personal Data Protection Act, 2023", 2023, "Union of India", "in_force"),
        ActNode("CPA", "CPA", "Consumer Protection Act, 2019", 2019, "Union of India", "in_force"),
    ]
    for a in acts:
        kg.add_act(a)

    # Seed sections & SUPERSEDES edges from all statutory mappings
    for m in ALL_MAPPINGS:
        old_id = f"{m.old_act.upper()}:{m.old_section.upper()}"
        new_id = f"{m.new_act.upper()}:{m.new_section.upper()}"
        if m.old_section.lower() != "new":
            kg.add_section(
                SectionNode(
                    section_id=old_id,
                    act_id=m.old_act,
                    section_number=m.old_section,
                    title=m.subject,
                    summary=m.summary,
                    amendment_date="1860-10-06" if m.old_act == "IPC" else "1973-01-25",
                )
            )
        kg.add_section(
            SectionNode(
                section_id=new_id,
                act_id=m.new_act,
                section_number=m.new_section,
                title=m.subject,
                summary=m.summary,
                amendment_date=m.effective_date,
            )
        )
        if m.old_section.lower() != "new":
            kg.add_edge(Edge(source_id=new_id, target_id=old_id, relation="SUPERSEDES", notes=m.key_changes))

    # Seed core Constitutional, Contract, IT, DPDP, and Consumer Protection sections
    extra_sections = [
        SectionNode("CONSTITUTION:14", "COI", "14", "Equality before law", "Part III", "The State shall not deny to any person equality before the law or the equal protection of the laws."),
        SectionNode("CONSTITUTION:19", "COI", "19", "Protection of certain rights regarding freedom of speech, etc.", "Part III", "Six fundamental freedoms subject to reasonable restrictions."),
        SectionNode("CONSTITUTION:21", "COI", "21", "Protection of life and personal liberty", "Part III", "No person shall be deprived of his life or personal liberty except according to procedure established by law."),
        SectionNode("CONSTITUTION:32", "COI", "32", "Remedies for enforcement of Fundamental Rights", "Part III", "Right to move the Supreme Court by writs of habeas corpus, mandamus, prohibition, quo warranto, and certiorari."),
        SectionNode("CONSTITUTION:226", "COI", "226", "Power of High Courts to issue certain writs", "Part VI", "High Court writ jurisdiction for Fundamental Rights and any other legal purpose."),
        SectionNode("ICA:10", "ICA", "10", "What agreements are contracts", "Chapter II", "Agreements made by free consent of competent parties for lawful consideration and lawful object."),
        SectionNode("ICA:27", "ICA", "27", "Agreement in restraint of trade, void", "Chapter II", "Every agreement by which any one is restrained from exercising a lawful profession, trade or business is to that extent void."),
        SectionNode("ICA:73", "ICA", "73", "Compensation for loss or damage caused by breach of contract", "Chapter VI", "Party suffering breach is entitled to receive compensation for naturally arising loss or damage."),
        SectionNode("ICA:74", "ICA", "74", "Compensation for breach of contract where penalty stipulated for", "Chapter VI", "Reasonable compensation not exceeding the stipulated liquidated damages or penalty."),
        SectionNode("IT ACT:43A", "ITA", "43A", "Compensation for failure to protect data", "Chapter IX", "Body corporate negligent in implementing reasonable security practices liable to pay damages (being superseded by DPDP Act 2023)."),
        SectionNode("IT ACT:66", "ITA", "66", "Computer related offences", "Chapter XI", "Dishonest or fraudulent acts under Section 43 punishable up to 3 years or Rs 5 lakh fine."),
        SectionNode("IT ACT:66C", "ITA", "66C", "Punishment for identity theft", "Chapter XI", "Fraudulent or dishonest use of electronic signature, password or unique identification feature."),
        SectionNode("IT ACT:66D", "ITA", "66D", "Punishment for cheating by personation by using computer resource", "Chapter XI", "Cheating by personation via communication device or computer resource (up to 3 years and Rs 1 lakh fine)."),
        SectionNode("IT ACT:79", "ITA", "79", "Exemption from liability of intermediary in certain cases", "Chapter XII", "Safe harbour for intermediaries observing due diligence and takedown compliance."),
        SectionNode("DPDP ACT:4", "DPDP", "4", "Grounds for processing personal data", "Chapter II", "Personal data may be processed only for a lawful purpose with consent or for certain legitimate uses."),
        SectionNode("DPDP ACT:6", "DPDP", "6", "Consent", "Chapter II", "Consent must be free, specific, informed, unconditional, and unambiguous with clear affirmative action, and withdrawable."),
        SectionNode("DPDP ACT:8", "DPDP", "8", "General obligations of Data Fiduciary", "Chapter II", "Reasonable security safeguards, personal data breach notification to Board and affected Data Principals, and erasure upon purpose completion."),
        SectionNode("DPDP ACT:11", "DPDP", "11", "Right to access information about personal data", "Chapter III", "Data Principal right to obtain summary of personal data processed and identities of Data Fiduciaries/Processors."),
        SectionNode("DPDP ACT:12", "DPDP", "12", "Right to correction and erasure of personal data", "Chapter III", "Right to correction, completion, updating, and erasure of personal data."),
        SectionNode("DPDP ACT:33", "DPDP", "33", "Penalties", "Chapter VIII", "Data Protection Board of India may impose penalties up to Rs 250 crore for breach of security safeguard obligations."),
        SectionNode("CPA:2(7)", "CPA", "2(7)", "Definition of Consumer", "Chapter I", "Person who buys goods or hires/avails services for consideration, including online/electronic transactions, excluding commercial resale."),
        SectionNode("CPA:35", "CPA", "35", "Manner in which complaint shall be made", "Chapter IV", "Filing consumer complaint before District Commission (including e-filing via e-Daakhil) where complainant resides or works."),
        SectionNode("CPA:69", "CPA", "69", "Limitation period", "Chapter IV", "Consumer complaint must be filed within 2 years from the date on which cause of action arose."),
    ]
    for s in extra_sections:
        kg.add_section(s)

    # Seed landmark judgments & CITES edges
    judgments = [
        JudgmentNode(
            "SC:PUTTASWAMY_2017",
            "Justice K.S. Puttaswamy (Retd.) v. Union of India",
            "(2017) 10 SCC 1",
            "Supreme Court of India",
            2017,
            "Nine-judge bench held that the Right to Privacy is a fundamental right intrinsic to Article 21 (life and personal liberty) and Part III of the Constitution.",
        ),
        JudgmentNode(
            "SC:ARNESH_KUMAR_2014",
            "Arnesh Kumar v. State of Bihar",
            "(2014) 8 SCC 273",
            "Supreme Court of India",
            2014,
            "Police must not automatically arrest in offences punishable with imprisonment up to 7 years (including IPC 498A / BNS 85); mandatory checklist and notice of appearance under CrPC 41A / BNSS 35(3).",
        ),
        JudgmentNode(
            "SC:LALITA_KUMARI_2014",
            "Lalita Kumari v. Government of Uttar Pradesh",
            "(2014) 2 SCC 1",
            "Supreme Court of India",
            2014,
            "Registration of FIR under CrPC 154 (now BNSS 173) is mandatory if the information discloses commission of a cognizable offence; preliminary inquiry permitted only in limited categories.",
        ),
        JudgmentNode(
            "SC:ARJUN_PANDITRAO_2020",
            "Arjun Panditrao Khotkar v. Kailash Kushanrao Gorantyal",
            "(2020) 7 SCC 1",
            "Supreme Court of India",
            2020,
            "Certificate under Section 65B(4) of the Indian Evidence Act (now Section 63 BSA 2023) is a mandatory condition precedent for admissibility of secondary electronic evidence.",
        ),
        JudgmentNode(
            "SC:SHREYA_SINGHAL_2015",
            "Shreya Singhal v. Union of India",
            "(2015) 5 SCC 1",
            "Supreme Court of India",
            2015,
            "Struck down Section 66A IT Act as violative of Article 19(1)(a) and read down Section 79(3)(b) intermediary takedown obligation to require actual knowledge via court order or government notification.",
        ),
        JudgmentNode(
            "SC:BHAJAN_LAL_1992",
            "State of Haryana v. Bhajan Lal",
            "1992 Supp (1) SCC 335",
            "Supreme Court of India",
            1992,
            "Laid down seven illustrative categories where High Courts may exercise inherent power under CrPC 482 (now BNSS 528) or Article 226 to quash an FIR or criminal proceedings.",
        ),
        JudgmentNode(
            "SC:KESAVANANDA_1973",
            "Kesavananda Bharati v. State of Kerala",
            "(1973) 4 SCC 225",
            "Supreme Court of India",
            1973,
            "Established the Basic Structure Doctrine: Parliament cannot amend the Constitution so as to destroy its basic structure.",
        ),
        JudgmentNode(
            "SC:SATENDER_ANTIL_2022",
            "Satender Kumar Antil v. Central Bureau of Investigation",
            "(2022) 10 SCC 51",
            "Supreme Court of India",
            2022,
            "Reiterated 'bail is the rule, jail is the exception'; strict compliance with CrPC 41/41A (now BNSS 35) and timely disposal of bail applications.",
        ),
    ]
    for j in judgments:
        kg.add_judgment(j)

    cites_edges = [
        Edge("SC:PUTTASWAMY_2017", "CONSTITUTION:21", "CITES", "Right to privacy as intrinsic to Article 21"),
        Edge("SC:PUTTASWAMY_2017", "DPDP ACT:4", "CITES", "Constitutional foundation for DPDP Act 2023"),
        Edge("SC:ARNESH_KUMAR_2014", "CRPC:41A", "CITES", "Mandatory notice of appearance"),
        Edge("SC:ARNESH_KUMAR_2014", "BNSS:35(3)", "CITES", "Codified in BNSS 35(3)"),
        Edge("SC:ARNESH_KUMAR_2014", "IPC:498A", "CITES", "Anti-automatic arrest guidelines in 498A"),
        Edge("SC:ARNESH_KUMAR_2014", "BNS:85", "CITES", "Applies to successor BNS Section 85"),
        Edge("SC:LALITA_KUMARI_2014", "CRPC:154", "CITES", "Mandatory FIR registration"),
        Edge("SC:LALITA_KUMARI_2014", "BNSS:173", "CITES", "Codified with 14-day preliminary inquiry in BNSS 173"),
        Edge("SC:ARJUN_PANDITRAO_2020", "IEA:65B", "CITES", "Mandatory 65B(4) certificate"),
        Edge("SC:ARJUN_PANDITRAO_2020", "BSA:63", "CITES", "Carried forward into BSA Section 63"),
        Edge("SC:SHREYA_SINGHAL_2015", "CONSTITUTION:19", "CITES", "Freedom of speech online"),
        Edge("SC:SHREYA_SINGHAL_2015", "IT ACT:79", "CITES", "Intermediary safe harbour read down"),
        Edge("SC:BHAJAN_LAL_1992", "CRPC:482", "CITES", "Seven categories for quashing FIR"),
        Edge("SC:BHAJAN_LAL_1992", "BNSS:528", "CITES", "Continues under BNSS 528"),
        Edge("SC:SATENDER_ANTIL_2022", "BNSS:35(3)", "CITES", "Bail guidelines and Section 35 compliance"),
    ]
    for e in cites_edges:
        kg.add_edge(e)

    kg.add_amendment(
        AmendmentNode(
            "AMEND:CRIMINAL_LAW_2023",
            "BNS",
            "Criminal Law Reform Acts 2023 (BNS, BNSS, BSA)",
            "2024-07-01",
            "Replaced IPC 1860, CrPC 1973, and Indian Evidence Act 1872 with BNS 2023, BNSS 2023, and BSA 2023 effective 1 July 2024.",
        )
    )
    kg.add_edge(Edge("AMEND:CRIMINAL_LAW_2023", "BNS", "AMENDS", "Enacted BNS 2023"))
    return kg
