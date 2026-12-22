"""Signature Citation Verifier for Indian Law RAG.

After generation, extracts every cited section number, constitutional article,
case name (X v. Y), and passage marker ([n]), checks each against the indexed
corpus and Legal Knowledge Graph, and verifies whether the cited text supports
the claim. Outputs per-claim status: Verified / Unsupported / Not found, and
flags or blocks unsupported claims.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any

from packages.legal_kg.graph import LegalKnowledgeGraph, get_default_kg
from packages.legal_kg.mappings import normalize_act
from packages.legal_kg.precedents import PRECEDENT_AUTHORITIES
from packages.rag.chunker import LegalChunk
from packages.rag.retriever import RetrievedPassage, tokenize

# Citation extraction patterns
_SECTION_ACT_RE = re.compile(
    r"(?i)\b(?:section|sec\.?|s\.)\s*(\d+[A-Za-z]?(?:\(\d+\))?)\s*(?:of\s+(?:the\s+)?)?"
    r"(BNS|BNSS|BSA|IPC|CrPC|Cr\.P\.C\.?|IEA|Indian Evidence Act|Indian Contract Act|ICA|IT Act|DPDP Act|DPDP|Consumer Protection Act|CPA)\b"
)
_ACT_SECTION_RE = re.compile(
    r"(?i)\b(BNS|BNSS|BSA|IPC|CrPC|IEA|ICA|IT Act|DPDP Act|CPA)\s*(?:section|sec\.?|s\.)?\s*(\d+[A-Za-z]?(?:\(\d+\))?)\b"
)
_ARTICLE_RE = re.compile(r"(?i)\bArticle\s+(\d+[A-Za-z]?(?:\(\d+\))?)\b")
# A party name is a run of capitalised words, optionally joined by "of", "for" or "&". "and" is
# left out so that "A v. B and C v. D" is read as two cases.
_PARTY_WORD = r"(?:M/s\.?|[A-Z][A-Za-z.&'’-]*|\([A-Z][A-Za-z]*\.?\))"
_PARTY = rf"{_PARTY_WORD}(?:\s+(?:(?:of|for|&)\s+)?{_PARTY_WORD}){{0,9}}"
_CASE_RE = re.compile(rf"(?<![A-Za-z])({_PARTY})\s+[vV]s?\.?\s+({_PARTY})")
# Words that introduce a citation and are not part of the first party's name
_CASE_SIGNAL_RE = re.compile(
    r"^(?:(?:Under|See|Also|In|Per|Citing|Following|Relying|On|And|But|The|As|Cf\.?|Refer|To|"
    r"Applying|Distinguishing)\s+)+"
)
_PASSAGE_MARKER_RE = re.compile(r"\[(\d+)\]")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\[])")
# Full stops that do not end a sentence: "v.", titles, and initials such as "K.S."
_ABBREVIATION_END_RE = re.compile(
    r"(?:\b(?:vs?|Nos?|Dr|Mr|Mrs|Ms|Smt|Sec|Art|Supp)|(?<![A-Za-z])[A-Z])\.$"
)

_PARTY_ALIASES = {
    "govt": "government",
    "state": "government",
    "up": "uttar pradesh",
    "mp": "madhya pradesh",
    "hp": "himachal pradesh",
    "ap": "andhra pradesh",
    "wb": "west bengal",
    "uoi": "union india",
    "cbi": "central bureau investigation",
}
_PARTY_NOISE = frozenset({"of", "the", "and", "for", "justice", "retd", "smt", "shri", "dr", "mr", "ms"})
_PUBLIC_PARTY = frozenset({"government", "union", "bureau"})
_COMMON_NAMES = frozenset({"kumar", "singh", "lal", "devi", "sharma"})

_STOPWORDS = frozenset(
    {
        "the", "and", "for", "that", "with", "this", "from", "under", "into", "shall",
        "have", "been", "being", "such", "which", "where", "when", "what", "who",
        "section", "article", "act", "code", "india", "indian", "law", "court",
        "provides", "states", "applies", "may", "can", "are", "was", "were", "not",
        "bns", "bnss", "bsa", "ipc", "crpc", "iea", "ica", "cpa", "dpdp", "sec",
    }
)


@dataclass(frozen=True)
class ExtractedCitation:
    raw: str
    kind: str  # "statute" | "article" | "case" | "passage"
    act: str = ""
    identifier: str = ""
    exists_in_corpus: bool = False
    matched_chunk_id: str | None = None
    matched_ref: str = ""
    source_excerpt: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ClaimVerification:
    claim: str
    status: str  # "verified" | "unsupported" | "not_found"
    confidence: float
    citations: list[ExtractedCitation] = field(default_factory=list)
    evidence_snippet: str = ""
    source_chunk_id: str | None = None
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "claim": self.claim,
            "status": self.status,
            "confidence": round(self.confidence, 3),
            "citations": [c.to_dict() for c in self.citations],
            "evidence_snippet": self.evidence_snippet,
            "source_chunk_id": self.source_chunk_id,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class VerificationReport:
    overall_status: str  # "verified" | "partially_verified" | "blocked"
    citation_accuracy: float
    hallucination_rate: float
    verified_count: int
    unsupported_count: int
    not_found_count: int
    claims: list[ClaimVerification]
    verified_answer: str
    flagged_claims: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "overall_status": self.overall_status,
            "citation_accuracy": round(self.citation_accuracy, 4),
            "hallucination_rate": round(self.hallucination_rate, 4),
            "verified_count": self.verified_count,
            "unsupported_count": self.unsupported_count,
            "not_found_count": self.not_found_count,
            "claims": [c.to_dict() for c in self.claims],
            "verified_answer": self.verified_answer,
            "flagged_claims": self.flagged_claims,
        }


def _norm_short_act(raw_act: str) -> str:
    low = raw_act.strip().lower()
    if "contract" in low or low == "ica":
        return "ICA"
    if "dpdp" in low:
        return "DPDP Act"
    if "consumer" in low or low == "cpa":
        return "CPA"
    if "it act" in low:
        return "IT Act"
    return normalize_act(raw_act)


def split_sentences(text: str) -> list[str]:
    """Split text into sentences without breaking at "v." in case names or at initials."""
    sentences: list[str] = []
    for part in _SENTENCE_SPLIT_RE.split(text.strip()):
        if sentences and _ABBREVIATION_END_RE.search(sentences[-1]):
            sentences[-1] = f"{sentences[-1]} {part}"
        elif part.strip():
            sentences.append(part.strip())
    return sentences


def _party_tokens(party: str) -> list[str]:
    """Normalise a party name; "D.K. Basu", "D. K. Basu" and "DK Basu" give the same tokens."""
    joined = re.sub(r"\b([A-Z])\.\s*(?=[A-Z]\b)", r"\1", party).lower()
    tokens: list[str] = []
    for word in re.findall(r"[a-z]+", joined.replace("'", "").replace("’", "")):
        if word not in _PARTY_NOISE:
            tokens.extend(_PARTY_ALIASES.get(word, word).split())
    return tokens


def _party_matches(cited: list[str], known: list[str], *, first: bool) -> bool:
    """True if the cited party is the known party, or a shortened form of it."""
    if not cited or not known:
        return False
    # Tolerate stray capitalised words on the outer side, e.g. "HIGH COURT OF DELHI Arnesh Kumar"
    inner = cited[-len(known) :] if first else cited[: len(known)]
    return set(cited) <= set(known) or inner == known


def case_names_match(cited: str, known: str) -> bool:
    """Compare two "X v. Y" names. Both parties must agree, not just some shared words."""
    cited_m, known_m = _CASE_RE.search(cited), _CASE_RE.search(known)
    if cited_m is None or known_m is None:
        return False
    distinctive = False
    for side in (1, 2):
        c, k = _party_tokens(cited_m.group(side)), _party_tokens(known_m.group(side))
        if not _party_matches(c, k, first=side == 1):
            return False
        if not _PUBLIC_PARTY & set(k) and (set(c) & set(k)) - _COMMON_NAMES:
            distinctive = True
    # "Kumar v. State of Bihar" is too vague to count as a match
    return distinctive


def extract_citations(text: str) -> list[ExtractedCitation]:
    """Extract all statute sections, constitutional articles, case names, and [n] markers."""
    found: list[ExtractedCitation] = []
    seen: set[tuple[str, str, str]] = set()

    for m in _SECTION_ACT_RE.finditer(text):
        sec, act = m.group(1), _norm_short_act(m.group(2))
        key = ("statute", act.upper(), sec.upper())
        if key not in seen:
            seen.add(key)
            found.append(ExtractedCitation(raw=m.group(0), kind="statute", act=act, identifier=sec))

    for m in _ACT_SECTION_RE.finditer(text):
        act, sec = _norm_short_act(m.group(1)), m.group(2)
        key = ("statute", act.upper(), sec.upper())
        if key not in seen:
            seen.add(key)
            found.append(ExtractedCitation(raw=m.group(0), kind="statute", act=act, identifier=sec))

    for m in _ARTICLE_RE.finditer(text):
        art = m.group(1)
        key = ("article", "CONSTITUTION", art.upper())
        if key not in seen:
            seen.add(key)
            found.append(ExtractedCitation(raw=m.group(0), kind="article", act="Constitution", identifier=art))

    for m in _CASE_RE.finditer(text):
        first = _CASE_SIGNAL_RE.sub("", re.sub(r"\s+", " ", m.group(1)))
        second = re.sub(r"\s+", " ", m.group(2)).strip(" ,.;:")
        if not first:
            continue
        case_name = f"{first} v. {second}"
        key = ("case", "JUDGMENT", case_name.lower())
        if key not in seen:
            seen.add(key)
            found.append(ExtractedCitation(raw=case_name, kind="case", act="Judgment", identifier=case_name))

    for m in _PASSAGE_MARKER_RE.finditer(text):
        idx = m.group(1)
        key = ("passage", "PASSAGE", idx)
        if key not in seen:
            seen.add(key)
            found.append(ExtractedCitation(raw=m.group(0), kind="passage", act="Passage", identifier=idx))

    return found


class CitationVerifier:
    """Checks every extracted citation against the corpus & KG, and scores claim entailment."""

    def __init__(
        self,
        corpus_chunks: list[LegalChunk],
        kg: LegalKnowledgeGraph | None = None,
        block_unsupported: bool = False,
        support_threshold: float = 0.22,
    ) -> None:
        self.corpus_chunks = corpus_chunks
        self.kg = kg or get_default_kg()
        self.block_unsupported = block_unsupported
        self.support_threshold = support_threshold

        # Build fast lookup indexes
        self._by_act_sec: dict[tuple[str, str], LegalChunk] = {}
        self._judgments: list[LegalChunk] = []
        # Judgments known to the app but without a corpus passage: (id, name, citation, excerpt)
        self._other_judgments: list[tuple[str, str, str, str]] = [
            (f"kg:{j.judgment_id}", j.case_name, j.citation, j.holding)
            for j in self.kg.judgments.values()
        ]
        for p in PRECEDENT_AUTHORITIES:
            excerpt = f"{p.topic}. {p.warning}"
            self._other_judgments.append((f"precedent:{p.case_name}", p.case_name, p.citation, excerpt))
            self._other_judgments.append(
                (f"precedent:{p.affecting_case}", p.affecting_case, p.affecting_citation, excerpt)
            )
        for ch in corpus_chunks:
            if ch.doc_type == "judgment":
                self._judgments.append(ch)
            else:
                base_sec = ch.section.upper().split("(")[0]
                self._by_act_sec[(ch.short_name.upper(), ch.section.upper())] = ch
                self._by_act_sec.setdefault((ch.short_name.upper(), base_sec), ch)
                # Also index superseded old act sections (e.g. IPC 420 -> BNS 318 chunk)
                if ch.supersedes:
                    for old_m in re.finditer(r"(?i)(IPC|CrPC|IEA)\s*(\d+[A-Za-z]?)", ch.supersedes):
                        self._by_act_sec.setdefault(
                            (old_m.group(1).upper(), old_m.group(2).upper()), ch
                        )

    def _resolve_citation(
        self, cit: ExtractedCitation, retrieved: list[RetrievedPassage]
    ) -> ExtractedCitation:
        if cit.kind == "passage":
            idx = int(cit.identifier)
            if 1 <= idx <= len(retrieved):
                ch = retrieved[idx - 1].chunk
                return ExtractedCitation(
                    raw=cit.raw,
                    kind=cit.kind,
                    act=ch.short_name,
                    identifier=cit.identifier,
                    exists_in_corpus=True,
                    matched_chunk_id=ch.chunk_id,
                    matched_ref=ch.canonical_ref,
                    source_excerpt=ch.text[:280],
                )
            return cit

        if cit.kind in {"statute", "article"}:
            act_key = "CONSTITUTION" if cit.kind == "article" else cit.act.upper()
            sec_full = cit.identifier.upper()
            sec_base = sec_full.split("(")[0]
            matched_chunk: LegalChunk | None = self._by_act_sec.get((act_key, sec_full)) or self._by_act_sec.get((act_key, sec_base))
            if matched_chunk is not None:
                return ExtractedCitation(
                    raw=cit.raw,
                    kind=cit.kind,
                    act=cit.act,
                    identifier=cit.identifier,
                    exists_in_corpus=True,
                    matched_chunk_id=matched_chunk.chunk_id,
                    matched_ref=matched_chunk.canonical_ref,
                    source_excerpt=matched_chunk.text[:280],
                )
            # Fall back to Legal Knowledge Graph check
            if self.kg.section_exists(act_key, sec_full):
                kg_sec = self.kg.sections.get(f"{act_key}:{sec_full}") or self.kg.sections.get(f"{act_key}:{sec_base}")
                return ExtractedCitation(
                    raw=cit.raw,
                    kind=cit.kind,
                    act=cit.act,
                    identifier=cit.identifier,
                    exists_in_corpus=True,
                    matched_chunk_id=f"kg:{act_key}:{sec_base}",
                    matched_ref=f"{cit.act} {cit.identifier} — {kg_sec.title}" if kg_sec else cit.raw,
                    source_excerpt=kg_sec.summary if kg_sec else "",
                )
            return cit

        if cit.kind == "case":
            for ch in self._judgments:
                if case_names_match(cit.identifier, ch.title):
                    return ExtractedCitation(
                        raw=cit.raw,
                        kind=cit.kind,
                        act="SC Judgment",
                        identifier=cit.identifier,
                        exists_in_corpus=True,
                        matched_chunk_id=ch.chunk_id,
                        matched_ref=ch.canonical_ref,
                        source_excerpt=ch.text[:280],
                    )
            for ref_id, name, citation, excerpt in self._other_judgments:
                if case_names_match(cit.identifier, name):
                    return ExtractedCitation(
                        raw=cit.raw,
                        kind=cit.kind,
                        act="SC Judgment",
                        identifier=cit.identifier,
                        exists_in_corpus=True,
                        matched_chunk_id=ref_id,
                        matched_ref=f"{name} ({citation})",
                        source_excerpt=excerpt,
                    )
            return cit

        return cit

    def _entailment_score(self, claim: str, evidence: str) -> float:
        """Compute lightweight NLI-inspired claim-to-evidence support score in [0, 1]."""
        # Strip explicit citation labels so only substantive claim words are scored
        substantive = _SECTION_ACT_RE.sub(" ", claim)
        substantive = _ACT_SECTION_RE.sub(" ", substantive)
        substantive = _ARTICLE_RE.sub(" ", substantive)
        substantive = _CASE_RE.sub(" ", substantive)
        substantive = _PASSAGE_MARKER_RE.sub(" ", substantive)
        claim_tokens = [
            t for t in tokenize(substantive) if len(t) > 2 and not t.isdigit() and t not in _STOPWORDS
        ]
        if not claim_tokens:
            return 1.0
        ev_tokens = set(tokenize(evidence))
        overlap = sum(1 for t in claim_tokens if t in ev_tokens)
        if overlap == 0:
            return 0.0
        base_score = overlap / len(claim_tokens)

        claim_nums = set(re.findall(r"\b\d+\b", substantive))
        ev_nums = set(re.findall(r"\b\d+\b", evidence))
        if claim_nums and ev_nums and (claim_nums & ev_nums):
            base_score = min(1.0, base_score + 0.15)
        return min(1.0, base_score)

    def verify(
        self,
        answer: str,
        retrieved_passages: list[RetrievedPassage],
    ) -> VerificationReport:
        """Verify every claim in the generated answer against retrieved passages & corpus."""
        raw_sentences = split_sentences(answer)
        if not raw_sentences:
            return VerificationReport(
                overall_status="blocked",
                citation_accuracy=0.0,
                hallucination_rate=1.0,
                verified_count=0,
                unsupported_count=0,
                not_found_count=0,
                claims=[],
                verified_answer="No verifiable legal claims were produced.",
                flagged_claims=[],
            )

        all_evidence_text = " ".join(p.chunk.text for p in retrieved_passages)
        chunk_lookup = {c.chunk_id: c for c in self.corpus_chunks}
        claim_results: list[ClaimVerification] = []
        flagged: list[str] = []
        output_lines: list[str] = []

        total_citations = 0
        valid_citations = 0

        for sentence in raw_sentences:
            # Skip pure boilerplate/disclaimer lines from penalty
            if sentence.lower().startswith(("disclaimer:", "note: nyayaai is informational")):
                output_lines.append(sentence)
                continue

            raw_cits = extract_citations(sentence)
            resolved = [self._resolve_citation(c, retrieved_passages) for c in raw_cits]

            for c in resolved:
                total_citations += 1
                if c.exists_in_corpus:
                    valid_citations += 1

            missing = [c for c in resolved if not c.exists_in_corpus]
            existing = [c for c in resolved if c.exists_in_corpus]

            if missing:
                missing_refs = ", ".join(c.raw for c in missing)
                claim_results.append(
                    ClaimVerification(
                        claim=sentence,
                        status="not_found",
                        confidence=0.0,
                        citations=resolved,
                        evidence_snippet="",
                        source_chunk_id=None,
                        reason=f"Cited authority not found in verified corpus: {missing_refs}",
                    )
                )
                flagged.append(sentence)
                if not self.block_unsupported:
                    output_lines.append(f"[UNVERIFIED CITATION: {missing_refs}] {sentence}")
                continue

            if existing:
                # Score entailment against the specific cited source chunks
                best_score = 0.0
                best_chunk_id: str | None = None
                best_excerpt = ""
                for c in existing:
                    ev_text = c.source_excerpt
                    if c.matched_chunk_id and c.matched_chunk_id in chunk_lookup:
                        ev_text = chunk_lookup[c.matched_chunk_id].text
                    score = self._entailment_score(sentence, ev_text)
                    if score >= best_score:
                        best_score = score
                        best_chunk_id = c.matched_chunk_id
                        best_excerpt = ev_text[:300]

                if best_score >= self.support_threshold:
                    claim_results.append(
                        ClaimVerification(
                            claim=sentence,
                            status="verified",
                            confidence=best_score,
                            citations=resolved,
                            evidence_snippet=best_excerpt,
                            source_chunk_id=best_chunk_id,
                            reason="Citation exists in corpus and evidence supports the claim.",
                        )
                    )
                    output_lines.append(sentence)
                else:
                    claim_results.append(
                        ClaimVerification(
                            claim=sentence,
                            status="unsupported",
                            confidence=best_score,
                            citations=resolved,
                            evidence_snippet=best_excerpt,
                            source_chunk_id=best_chunk_id,
                            reason="Cited authority exists, but its text does not sufficiently entail this claim.",
                        )
                    )
                    flagged.append(sentence)
                    if not self.block_unsupported:
                        output_lines.append(f"[FLAGGED - WEAK SUPPORT] {sentence}")
            else:
                # No explicit citation in sentence — check if grounded in retrieved evidence
                best_score = 0.0
                best_passage: RetrievedPassage | None = None
                for p in retrieved_passages:
                    sc = self._entailment_score(sentence, p.chunk.text)
                    if sc > best_score:
                        best_score = sc
                        best_passage = p
                if best_score >= max(self.support_threshold + 0.15, 0.38) and best_passage is not None:
                    claim_results.append(
                        ClaimVerification(
                            claim=sentence,
                            status="verified",
                            confidence=best_score,
                            citations=[],
                            evidence_snippet=best_passage.chunk.text[:260],
                            source_chunk_id=best_passage.chunk.chunk_id,
                            reason="Claim is grounded in retrieved statutory/judgment text.",
                        )
                    )
                    output_lines.append(sentence)
                else:
                    claim_results.append(
                        ClaimVerification(
                            claim=sentence,
                            status="unsupported",
                            confidence=best_score,
                            citations=[],
                            evidence_snippet=all_evidence_text[:200],
                            source_chunk_id=None,
                            reason="Claim lacks an explicit verified citation and sufficient corpus support.",
                        )
                    )
                    flagged.append(sentence)
                    if not self.block_unsupported:
                        output_lines.append(f"[UNSUPPORTED CLAIM] {sentence}")

        verified_cnt = sum(1 for c in claim_results if c.status == "verified")
        unsupported_cnt = sum(1 for c in claim_results if c.status == "unsupported")
        not_found_cnt = sum(1 for c in claim_results if c.status == "not_found")
        total_claims = max(len(claim_results), 1)

        citation_accuracy = (
            valid_citations / total_citations
            if total_citations > 0
            else (verified_cnt / total_claims)
        )
        hallucination_rate = (unsupported_cnt + not_found_cnt) / total_claims

        if verified_cnt == len(claim_results) and verified_cnt > 0:
            overall = "verified"
        elif verified_cnt > 0:
            overall = "partially_verified"
        else:
            overall = "blocked"

        verified_text = (
            " ".join(output_lines).strip()
            if output_lines
            else "All generated claims failed citation verification and were blocked."
        )

        return VerificationReport(
            overall_status=overall,
            citation_accuracy=citation_accuracy,
            hallucination_rate=hallucination_rate,
            verified_count=verified_cnt,
            unsupported_count=unsupported_cnt,
            not_found_count=not_found_cnt,
            claims=claim_results,
            verified_answer=verified_text,
            flagged_claims=flagged,
        )
