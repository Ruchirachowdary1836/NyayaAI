# ADR 0002: Hybrid RAG, Section-Aware Chunking, and Verified Citation Pipeline

## Status
Accepted

## Context
Legal AI systems suffer from hallucinated statute sections (especially after India's 2023 criminal law transition from IPC/CrPC/IEA to BNS/BNSS/BSA) and misattributed case law. Structural `[n]` checking alone cannot verify whether a cited section actually exists in the corpus or semantically supports the generated claim.

## Decision
1. **Section-Aware Chunking**: Every chunk preserves structured metadata (`act`, `short_name`, `chapter`, `section`, `title`, `amendment_date`, `jurisdiction`, `doc_type`, `year`).
2. **Hybrid Retrieval + Reranking**: Combine Okapi BM25 (exact section/statute token matching) with dense semantic embeddings (BGE-M3 / MiniLM / TF-IDF+SVD lightweight local fallback) via Reciprocal Rank Fusion (`rrf_k=60`), followed by a cross-encoder / lexical-semantic reranker and metadata filtering (`jurisdiction`, `act`, `year_from`, `year_to`).
3. **Signature Citation Verifier**:
   - Extract explicit citations from generated text: section references (e.g. `Section 103 BNS`, `BNS 103`, `Article 21`, `Section 43A IT Act`), case names (`X v. Y`), and passage markers (`[1]`).
   - Verify existence against the indexed corpus and legal knowledge graph.
   - Verify claim-to-evidence support using token/NLI entailment scoring (with optional LLM-judge escalation when an LLM provider is configured).
   - Assign each claim a status: `verified`, `unsupported`, or `not_found`. Unsupported/not-found claims are flagged or blocked before reaching the user, and surfaced as interactive citation chips with source popovers in the UI.

## Consequences
- Guarantees deterministic, auditable citation verification both online (with LLM judge) and offline/CI (fast NLI/entailment scorer).
- Prevents fabricated BNS/IPC section numbers from passing silently to end users.
