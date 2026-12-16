"""Hybrid Legal Retrieval Engine: BM25 + Dense Embeddings + RRF + Reranker + Metadata Filters."""

from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from packages.rag.cache import CacheStore
from packages.rag.chunker import LegalChunk
from packages.rag.corpus import load_builtin_chunks
from packages.rag.sanitizer import sanitize_retrieved_text

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text)]


@dataclass(frozen=True)
class RetrievalFilters:
    jurisdiction: str | None = None
    act: str | None = None
    doc_type: str | None = None
    year_from: int | None = None
    year_to: int | None = None

    def matches(self, chunk: LegalChunk) -> bool:
        if self.jurisdiction and self.jurisdiction.lower() not in chunk.jurisdiction.lower():
            return False
        if self.act:
            needle = self.act.lower()
            if needle not in chunk.act.lower() and needle != chunk.short_name.lower():
                return False
        if self.doc_type and chunk.doc_type.lower() != self.doc_type.lower():
            return False
        if self.year_from is not None and chunk.year < self.year_from:
            return False
        if self.year_to is not None and chunk.year > self.year_to:
            return False
        return True


@dataclass(frozen=True)
class RetrievedPassage:
    chunk: LegalChunk
    score: float
    rank: int
    bm25_score: float = 0.0
    dense_score: float = 0.0
    rerank_score: float = 0.0
    sanitized_text: str = ""
    scores: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk.chunk_id,
            "doc_id": self.chunk.doc_id,
            "act": self.chunk.act,
            "short_name": self.chunk.short_name,
            "chapter": self.chunk.chapter,
            "section": self.chunk.section,
            "title": self.chunk.title,
            "canonical_ref": self.chunk.canonical_ref,
            "jurisdiction": self.chunk.jurisdiction,
            "amendment_date": self.chunk.amendment_date,
            "doc_type": self.chunk.doc_type,
            "year": self.chunk.year,
            "citation": self.chunk.citation,
            "supersedes": self.chunk.supersedes,
            "text": self.sanitized_text or self.chunk.text,
            "score": round(self.score, 4),
            "rank": self.rank,
            "scores": {k: round(v, 4) for k, v in self.scores.items()},
        }


class LocalDenseEncoder:
    """Dense encoder using sentence-transformers if enabled & installed, else fast local TF-IDF + SVD."""

    def __init__(self, texts: list[str], model_name: str | None = None) -> None:
        self.model_name = model_name or os.getenv("EMBEDDING_MODEL", "tfidf-svd-local")
        self._st_model = None
        self._vectorizer: TfidfVectorizer | None = None
        self._svd: TruncatedSVD | None = None

        use_st = os.getenv("USE_SENTENCE_TRANSFORMERS", "false").lower() == "true"
        if use_st and self.model_name != "tfidf-svd-local":
            try:
                from sentence_transformers import SentenceTransformer

                self._st_model = SentenceTransformer(self.model_name)
                self.vectors = np.asarray(
                    self._st_model.encode(texts, normalize_embeddings=True, show_progress_bar=False),
                    dtype=np.float32,
                )
                return
            except Exception:
                self._st_model = None

        # Zero-API-cost, fast local semantic vector space (TF-IDF bigrams + TruncatedSVD)
        self._vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1, max_features=8192)
        tfidf = self._vectorizer.fit_transform(texts)
        n_components = min(96, max(2, min(tfidf.shape) - 1))
        self._svd = TruncatedSVD(n_components=n_components, random_state=42)
        reduced = self._svd.fit_transform(tfidf)
        self.vectors = normalize(reduced).astype(np.float32)

    def encode_query(self, query: str) -> np.ndarray:
        if self._st_model is not None:
            vec = self._st_model.encode([query], normalize_embeddings=True, show_progress_bar=False)
            return np.asarray(vec[0], dtype=np.float32)
        assert self._vectorizer is not None and self._svd is not None
        q_tfidf = self._vectorizer.transform([query])
        q_svd = self._svd.transform(q_tfidf)
        return normalize(q_svd)[0].astype(np.float32)


class LegalReranker:
    """Cross-encoder reranker (sentence-transformers CrossEncoder if enabled, else legal-aware lexical-semantic scorer)."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or os.getenv("RERANKER_MODEL", "legal-lexical-cross")
        self._cross_encoder = None
        use_ce = os.getenv("USE_CROSS_ENCODER", "false").lower() == "true"
        if use_ce and self.model_name != "legal-lexical-cross":
            try:
                from sentence_transformers import CrossEncoder

                self._cross_encoder = CrossEncoder(self.model_name)
            except Exception:
                self._cross_encoder = None

    def rerank(self, query: str, candidates: list[RetrievedPassage], top_k: int) -> list[RetrievedPassage]:
        if not candidates:
            return []
        if self._cross_encoder is not None:
            pairs = [(query, f"{c.chunk.canonical_ref} {c.chunk.title}: {c.chunk.text}") for c in candidates]
            raw_scores = self._cross_encoder.predict(pairs)
            rescored = [
                (float(score), c) for score, c in zip(raw_scores, candidates, strict=False)
            ]
        else:
            q_tokens = set(tokenize(query))
            q_nums = set(re.findall(r"\b\d+[A-Za-z]?\b", query.lower()))
            rescored = []
            for c in candidates:
                header_tokens = set(
                    tokenize(f"{c.chunk.short_name} {c.chunk.section} {c.chunk.title} {c.chunk.supersedes}")
                )
                body_tokens = set(tokenize(c.chunk.text))
                header_overlap = len(q_tokens & header_tokens) / max(len(q_tokens), 1)
                body_overlap = len(q_tokens & body_tokens) / max(len(q_tokens), 1)
                sec_match_bonus = 0.35 if (q_nums and c.chunk.section.lower().split("(")[0] in q_nums) else 0.0
                sup_nums = set(re.findall(r"\b\d+[A-Za-z]?\b", c.chunk.supersedes.lower()))
                supersede_bonus = 0.25 if (q_nums & sup_nums) else 0.0
                # Combine RRF prior with exact section/title/body relevance
                ce_score = (
                    0.40 * c.score * 30.0
                    + 0.30 * header_overlap
                    + 0.20 * body_overlap
                    + sec_match_bonus
                    + supersede_bonus
                )
                rescored.append((ce_score, c))

        rescored.sort(key=lambda item: (-item[0], item[1].chunk.chunk_id))
        return [
            RetrievedPassage(
                chunk=c.chunk,
                score=ce_score,
                rank=idx,
                bm25_score=c.bm25_score,
                dense_score=c.dense_score,
                rerank_score=ce_score,
                sanitized_text=sanitize_retrieved_text(c.chunk.text),
                scores={
                    "bm25": c.bm25_score,
                    "dense": c.dense_score,
                    "rrf": c.score,
                    "rerank": ce_score,
                },
            )
            for idx, (ce_score, c) in enumerate(rescored[:top_k], start=1)
        ]


class HybridLegalRetriever:
    """Hybrid BM25 + Dense + Reciprocal Rank Fusion + Reranker + Metadata Filter retriever."""

    def __init__(
        self,
        chunks: list[LegalChunk] | None = None,
        rrf_k: int = 60,
        cache: CacheStore | None = None,
    ) -> None:
        self.chunks: list[LegalChunk] = chunks if chunks is not None else load_builtin_chunks()
        self.rrf_k = rrf_k
        self.cache = cache or CacheStore()
        self._chunk_by_id: dict[str, LegalChunk] = {c.chunk_id: c for c in self.chunks}

        corpus_texts = [
            f"{c.act} {c.short_name} Section {c.section} {c.title} {c.supersedes} {c.chapter} {c.text}"
            for c in self.chunks
        ]
        self._bm25 = BM25Okapi([tokenize(t) for t in corpus_texts]) if corpus_texts else None
        self._dense = LocalDenseEncoder(corpus_texts) if corpus_texts else None
        self._reranker = LegalReranker()

    def search(
        self,
        query: str,
        top_k: int = 5,
        mode: str = "hybrid_rerank",  # "bm25" | "dense" | "hybrid" | "hybrid_rerank"
        filters: RetrievalFilters | None = None,
    ) -> list[RetrievedPassage]:
        if not self.chunks or not query.strip():
            return []

        cache_key = self.cache.make_key(
            "retrieval",
            {"q": query.strip().lower(), "k": top_k, "mode": mode, "f": asdict(filters) if filters else None},
        )
        cached = self.cache.get_json(cache_key)
        if cached is not None:
            return [
                RetrievedPassage(
                    chunk=self._chunk_by_id[item["chunk_id"]],
                    score=item["score"],
                    rank=item["rank"],
                    bm25_score=item["bm25_score"],
                    dense_score=item["dense_score"],
                    rerank_score=item["rerank_score"],
                    sanitized_text=item["sanitized_text"],
                    scores=item["scores"],
                )
                for item in cached
                if item["chunk_id"] in self._chunk_by_id
            ]

        eligible_indices = [
            idx for idx, chunk in enumerate(self.chunks) if filters is None or filters.matches(chunk)
        ]
        if not eligible_indices:
            return []

        pool_k = min(len(eligible_indices), max(top_k * 4, 15))
        bm25_raw = self._bm25.get_scores(tokenize(query)) if self._bm25 else np.zeros(len(self.chunks))
        if self._dense is not None:
            q_vec = self._dense.encode_query(query)
            dense_raw = self._dense.vectors @ q_vec
        else:
            dense_raw = np.zeros(len(self.chunks))

        bm25_ranked = sorted(eligible_indices, key=lambda i: (-float(bm25_raw[i]), self.chunks[i].chunk_id))[:pool_k]
        dense_ranked = sorted(eligible_indices, key=lambda i: (-float(dense_raw[i]), self.chunks[i].chunk_id))[:pool_k]

        bm25_rank_map = {idx: r for r, idx in enumerate(bm25_ranked, start=1)}
        dense_rank_map = {idx: r for r, idx in enumerate(dense_ranked, start=1)}

        if mode == "bm25":
            ordered_idx = bm25_ranked[:top_k]
            passages = [
                RetrievedPassage(
                    chunk=self.chunks[i],
                    score=float(bm25_raw[i]),
                    rank=rank,
                    bm25_score=float(bm25_raw[i]),
                    dense_score=float(dense_raw[i]),
                    sanitized_text=sanitize_retrieved_text(self.chunks[i].text),
                    scores={"bm25": float(bm25_raw[i])},
                )
                for rank, i in enumerate(ordered_idx, start=1)
            ]
        elif mode == "dense":
            ordered_idx = dense_ranked[:top_k]
            passages = [
                RetrievedPassage(
                    chunk=self.chunks[i],
                    score=float(dense_raw[i]),
                    rank=rank,
                    bm25_score=float(bm25_raw[i]),
                    dense_score=float(dense_raw[i]),
                    sanitized_text=sanitize_retrieved_text(self.chunks[i].text),
                    scores={"dense": float(dense_raw[i])},
                )
                for rank, i in enumerate(ordered_idx, start=1)
            ]
        else:
            candidate_ids = set(bm25_ranked) | set(dense_ranked)
            rrf_scores: dict[int, float] = {}
            for i in candidate_ids:
                score = 0.0
                if i in bm25_rank_map:
                    score += 1.0 / (self.rrf_k + bm25_rank_map[i])
                if i in dense_rank_map:
                    score += 1.0 / (self.rrf_k + dense_rank_map[i])
                rrf_scores[i] = score
            fused_idx = sorted(candidate_ids, key=lambda i: (-rrf_scores[i], self.chunks[i].chunk_id))
            fused_passages = [
                RetrievedPassage(
                    chunk=self.chunks[i],
                    score=rrf_scores[i],
                    rank=rank,
                    bm25_score=float(bm25_raw[i]),
                    dense_score=float(dense_raw[i]),
                    sanitized_text=sanitize_retrieved_text(self.chunks[i].text),
                    scores={"bm25": float(bm25_raw[i]), "dense": float(dense_raw[i]), "rrf": rrf_scores[i]},
                )
                for rank, i in enumerate(fused_idx[:pool_k], start=1)
            ]
            passages = (
                self._reranker.rerank(query, fused_passages, top_k=top_k)
                if mode == "hybrid_rerank"
                else fused_passages[:top_k]
            )

        self.cache.set_json(
            cache_key,
            [
                {
                    "chunk_id": p.chunk.chunk_id,
                    "score": p.score,
                    "rank": p.rank,
                    "bm25_score": p.bm25_score,
                    "dense_score": p.dense_score,
                    "rerank_score": p.rerank_score,
                    "sanitized_text": p.sanitized_text,
                    "scores": p.scores,
                }
                for p in passages
            ],
            ttl=600,
        )
        return passages

    def lookup_section(self, act: str, section: str) -> LegalChunk | None:
        act_l = act.strip().lower()
        sec_l = section.strip().lower().split("(")[0]
        for chunk in self.chunks:
            if (
                chunk.short_name.lower() == act_l
                or act_l in chunk.act.lower()
            ) and chunk.section.lower().split("(")[0] == sec_l:
                return chunk
        return None


@lru_cache(maxsize=1)
def get_default_retriever(extra_jsonl: str | None = None) -> HybridLegalRetriever:
    extra = Path(extra_jsonl) if extra_jsonl else None
    return HybridLegalRetriever(load_builtin_chunks(extra))
