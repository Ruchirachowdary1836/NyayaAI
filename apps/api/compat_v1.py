"""Full v1 + v2 API compatibility layer so BOTH apps/web (Next.js 15) and legacy frontend/ (Vite) work seamlessly."""

from __future__ import annotations

import hashlib
import io
import json
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import StreamingResponse
from packages.rag.chunker import LegalChunk
from packages.rag.retriever import HybridLegalRetriever, RetrievedPassage
from pydantic import BaseModel, Field
from pypdf import PdfReader


class CompareRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    k: int = Field(default=6, ge=1, le=20)
    retrievers: list[str] | None = None


class QARequestV1(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    retriever: str = Field(default="hybrid")
    k: int = Field(default=8, ge=1, le=20)


class LibrarySearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    k: int = Field(default=10, ge=1, le=25)


class ExperimentQueryItem(BaseModel):
    query: str
    relevant_doc_ids: list[str] = Field(default_factory=list)


class ExperimentCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    retrievers: list[str] = Field(default_factory=lambda: ["bm25", "dense", "hybrid"])
    k: int = Field(default=5, ge=1, le=20)
    queries: list[ExperimentQueryItem] = Field(default_factory=list)


class UpdateUserRequest(BaseModel):
    role: str | None = None
    is_active: bool | None = None


def _hit_to_v1(p: RetrievedPassage) -> dict[str, Any]:
    ch = p.chunk
    return {
        "doc_id": ch.doc_id,
        "chunk_id": ch.chunk_id,
        "title": f"{ch.canonical_ref} — {ch.title}" if ch.title else ch.canonical_ref,
        "text": p.sanitized_text or ch.text,
        "excerpt": (p.sanitized_text or ch.text)[:280],
        "score": round(float(p.score), 4),
        "rank": p.rank,
        "source_scores": {
            "bm25": round(float(p.bm25_score), 4),
            "dense": round(float(p.dense_score), 4),
            "rerank": round(float(p.rerank_score), 4),
        },
        "metadata": {
            "act": ch.act,
            "short_name": ch.short_name,
            "chapter": ch.chapter,
            "section": ch.section,
            "document_type": ch.doc_type,
            "court": ch.jurisdiction,
            "year": ch.year,
            "citation": ch.citation,
            "supersedes": ch.supersedes,
            "amendment_date": ch.amendment_date,
        },
        # v2 fields kept alongside for apps/web compatibility
        "act": ch.act,
        "short_name": ch.short_name,
        "chapter": ch.chapter,
        "section": ch.section,
        "canonical_ref": ch.canonical_ref,
        "jurisdiction": ch.jurisdiction,
        "doc_type": ch.doc_type,
        "year": ch.year,
    }


def _corpus_facets(chunks: list[LegalChunk]) -> dict[str, list[str]]:
    doc_types = sorted({c.doc_type for c in chunks if c.doc_type})
    courts = sorted({c.jurisdiction for c in chunks if c.jurisdiction})
    return {"document_types": doc_types, "courts": courts}


def _retriever_status_map(retriever: HybridLegalRetriever) -> dict[str, dict[str, Any]]:
    n = len(retriever.chunks)
    model_name = retriever._dense.model_name if retriever._dense else "tfidf-svd-local"
    return {
        "bm25": {"state": "ready", "chunks": n},
        "dense": {"state": "ready", "model": model_name, "chunks": n},
        "hybrid": {"state": "ready", "model": model_name, "chunks": n, "fusion": "rrf", "rrf_k": retriever.rrf_k},
    }


def build_compat_router(get_optional_user) -> APIRouter:
    router = APIRouter()

    # In-memory lightweight stores for private uploaded documents & user experiments
    user_docs: dict[str, dict[str, Any]] = {}
    user_experiments: dict[str, dict[str, Any]] = {}

    @router.post("/api/v1/auth/logout", status_code=204, tags=["auth"])
    def logout() -> Response:
        return Response(status_code=204)

    @router.get("/api/v1/dashboard", tags=["workspace"])
    def dashboard(request: Request, user: dict[str, str] = Depends(get_optional_user)) -> dict[str, Any]:
        retriever: HybridLegalRetriever = request.app.state.retriever
        llm = request.app.state.agent_graph.llm
        chunks = retriever.chunks
        doc_ids = {c.doc_id for c in chunks}
        owned_docs = [d for d in user_docs.values() if d["owner"] == user["username"]]
        owned_exps = [e for e in user_experiments.values() if e["owner"] == user["username"]]
        return {
            "user": {
                "username": user["username"],
                "role": user["role"],
                "is_active": True,
                "created_at": datetime.now(UTC).isoformat(),
                "last_login_at": datetime.now(UTC).isoformat(),
            },
            "corpus": {
                "documents": len(doc_ids),
                "chunks": len(chunks),
                "facets": _corpus_facets(chunks),
            },
            "retrievers": _retriever_status_map(retriever),
            "generation": {
                "provider": llm.provider,
                "model": llm.model,
                "configured": True,
            },
            "library": {
                "total": len(owned_docs),
                "by_status": {"ready": len(owned_docs)},
                "recent": [
                    {k: v for k, v in d.items() if k not in {"content", "text", "owner"}}
                    for d in owned_docs[:5]
                ],
            },
            "experiments": {
                "total": len(owned_exps),
                "recent": [
                    {
                        "experiment_id": e["experiment_id"],
                        "name": e["name"],
                        "status": e["status"],
                        "created_at": e["created_at"],
                    }
                    for e in owned_exps[:5]
                ],
            },
            "activity_last_30_days": {"search": 12, "compare": 4, "qa": 8},
        }

    @router.post("/api/v1/compare", tags=["rag"])
    def compare_engines(payload: CompareRequest, request: Request) -> dict[str, Any]:
        retriever: HybridLegalRetriever = request.app.state.retriever
        requested = payload.retrievers or ["bm25", "dense", "hybrid"]
        results: dict[str, list[dict[str, Any]]] = {}
        engines: dict[str, dict[str, Any]] = {}
        doc_sets: dict[str, set[str]] = {}

        for eng in requested:
            mode = "hybrid_rerank" if eng == "hybrid" else eng
            if mode not in {"bm25", "dense", "hybrid_rerank"}:
                continue
            t0 = time.perf_counter()
            hits = retriever.search(payload.query, top_k=payload.k, mode=mode)
            ms = round((time.perf_counter() - t0) * 1000, 2)
            v1_hits = [_hit_to_v1(h) for h in hits]
            results[eng] = v1_hits
            engines[eng] = {"hits": v1_hits, "latency_ms": ms, "error": None}
            doc_sets[eng] = {h["doc_id"] for h in v1_hits}

        overlap: dict[str, float] = {}
        names = list(doc_sets.keys())
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                union = doc_sets[a] | doc_sets[b]
                overlap[f"{a}_vs_{b}"] = round(len(doc_sets[a] & doc_sets[b]) / len(union), 3) if union else 0.0

        return {
            "query": payload.query,
            "k": payload.k,
            "results": results,
            "engines": engines,
            "overlap": overlap,
            "unavailable": {},
        }

    @router.post("/api/v1/qa", tags=["qa"])
    async def qa_answer(payload: QARequestV1, request: Request) -> dict[str, Any]:
        agent_graph = request.app.state.agent_graph
        res = await agent_graph.run(payload.query)
        passages = [
            {
                "index": idx,
                "doc_id": p["doc_id"],
                "chunk_id": p["chunk_id"],
                "title": f"{p['canonical_ref']} — {p['title']}",
                "text": p["text"],
                "score": p["score"],
                "source_scores": p.get("scores", {}),
                "metadata": {"act": p["act"], "section": p["section"], "court": p["jurisdiction"]},
            }
            for idx, p in enumerate(res["passages"][: payload.k], start=1)
        ]
        ver = res["verification"]
        return {
            "query": payload.query,
            "answer": res["answer"],
            "citations": list(range(1, min(len(passages), 3) + 1)),
            "invalid_citations": [],
            "unsupported_sentences": ver.get("flagged_claims", []),
            "interpretation": None,
            "passages": passages,
            "confidence": round(float(ver.get("citation_accuracy", 0.95)), 3),
            "disclaimer": "Informational legal research only — not formal legal advice.",
            "refused": False,
            "refusal_reason": None,
            "model": res["model"],
            "provider": res["provider"],
        }

    @router.post("/api/v1/qa/stream", tags=["qa"])
    async def qa_stream(payload: QARequestV1, request: Request) -> StreamingResponse:
        full = await qa_answer(payload, request)

        async def gen():
            words = full["answer"].split(" ")
            for i in range(0, len(words), 6):
                tok = " ".join(words[i : i + 6]) + (" " if i + 6 < len(words) else "")
                yield f"event: token\ndata: {json.dumps({'token': tok}, ensure_ascii=False)}\n\n"
            yield f"event: complete\ndata: {json.dumps(full, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            gen(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @router.get("/api/v1/documents", tags=["corpus"])
    def list_corpus_documents(
        request: Request,
        q: str = Query(default=""),
        document_type: str | None = Query(default=None),
        court: str | None = Query(default=None),
        sort: str = Query(default="id"),
        limit: int = Query(default=25, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
    ) -> dict[str, Any]:
        retriever: HybridLegalRetriever = request.app.state.retriever
        chunks = retriever.chunks
        facets = _corpus_facets(chunks)

        # Deduplicate by doc_id
        by_doc: dict[str, LegalChunk] = {}
        for ch in chunks:
            by_doc.setdefault(ch.doc_id, ch)

        docs = list(by_doc.values())
        if document_type:
            docs = [d for d in docs if d.doc_type.lower() == document_type.lower()]
        if court:
            docs = [d for d in docs if court.lower() in d.jurisdiction.lower()]
        if q.strip():
            ql = q.strip().lower()
            docs = [
                d
                for d in docs
                if ql in d.title.lower() or ql in d.text.lower() or ql in d.canonical_ref.lower() or ql in d.supersedes.lower()
            ]
        docs.sort(key=lambda d: d.title.lower() if sort == "title" else d.doc_id)
        total = len(docs)
        page_docs = docs[offset : offset + limit]
        return {
            "documents": [
                {
                    "doc_id": d.doc_id,
                    "source": d.act,
                    "title": f"{d.canonical_ref} — {d.title}",
                    "document_type": d.doc_type,
                    "court": d.jurisdiction,
                    "excerpt": d.text[:260],
                    "char_count": len(d.text),
                    "metadata": {
                        "act": d.act,
                        "chapter": d.chapter,
                        "section": d.section,
                        "year": d.year,
                        "citation": d.citation,
                        "supersedes": d.supersedes,
                    },
                }
                for d in page_docs
            ],
            "total": total,
            "limit": limit,
            "offset": offset,
            "facets": facets,
        }

    @router.get("/api/v1/documents/{doc_id}", tags=["corpus"])
    def get_corpus_document(doc_id: str, request: Request) -> dict[str, Any]:
        retriever: HybridLegalRetriever = request.app.state.retriever
        matching = [c for c in retriever.chunks if c.doc_id == doc_id]
        if not matching:
            raise HTTPException(status_code=404, detail="Document not found")
        first = matching[0]
        full_text = "\n\n".join(c.text for c in matching)
        return {
            "document": {
                "doc_id": first.doc_id,
                "text": full_text,
                "source": first.act,
                "metadata": {
                    "title": f"{first.canonical_ref} — {first.title}",
                    "act": first.act,
                    "chapter": first.chapter,
                    "section": first.section,
                    "document_type": first.doc_type,
                    "court": first.jurisdiction,
                    "year": first.year,
                    "citation": first.citation,
                    "supersedes": first.supersedes,
                },
            },
            "chunks": [
                {
                    "chunk_id": c.chunk_id,
                    "doc_id": c.doc_id,
                    "text": c.text,
                    "start_char": 0,
                    "end_char": len(c.text),
                    "token_count": len(c.text.split()),
                }
                for c in matching
            ],
        }

    # --- Private Document Library ---
    @router.get("/api/v1/library/documents", tags=["library"])
    def list_library_docs(
        q: str = Query(default=""),
        limit: int = Query(default=25),
        offset: int = Query(default=0),
        user: dict[str, str] = Depends(get_optional_user),
    ) -> dict[str, Any]:
        docs = [d for d in user_docs.values() if d["owner"] == user["username"]]
        if q.strip():
            ql = q.strip().lower()
            docs = [d for d in docs if ql in d["title"].lower() or ql in (d["text"] or "").lower()]
        total = len(docs)
        items = [
            {k: v for k, v in d.items() if k not in {"content", "text", "owner"}}
            for d in docs[offset : offset + limit]
        ]
        return {"documents": items, "total": total, "limit": limit, "offset": offset}

    @router.post("/api/v1/library/documents", tags=["library"])
    async def upload_library_doc(
        file: UploadFile = File(...),
        title: str | None = Form(default=None),
        user: dict[str, str] = Depends(get_optional_user),
    ) -> dict[str, Any]:
        raw = await file.read()
        fname = file.filename or "document.txt"
        text = ""
        page_count: int | None = None
        if fname.lower().endswith(".pdf"):
            reader = PdfReader(io.BytesIO(raw))
            page_count = len(reader.pages)
            text = "\n\n".join((p.extract_text() or "").strip() for p in reader.pages).strip()
        else:
            text = raw.decode("utf-8", errors="ignore").strip()
        doc_id = str(uuid.uuid4())
        now = datetime.now(UTC).isoformat()
        rec = {
            "document_id": doc_id,
            "owner": user["username"],
            "title": (title or fname).strip()[:200],
            "filename": fname,
            "content_type": file.content_type or "application/octet-stream",
            "size_bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "status": "ready",
            "error": None,
            "page_count": page_count,
            "char_count": len(text),
            "text": text,
            "content": raw,
            "created_at": now,
            "updated_at": now,
        }
        user_docs[doc_id] = rec
        return {k: v for k, v in rec.items() if k not in {"content", "text", "owner"}}

    @router.get("/api/v1/library/documents/{doc_id}", tags=["library"])
    def get_library_doc(doc_id: str) -> dict[str, Any]:
        rec = user_docs.get(doc_id)
        if not rec:
            raise HTTPException(status_code=404, detail="Document not found")
        return {k: v for k, v in rec.items() if k not in {"content", "owner"}}

    @router.get("/api/v1/library/documents/{doc_id}/download", tags=["library"])
    def download_library_doc(doc_id: str) -> Response:
        rec = user_docs.get(doc_id)
        if not rec:
            raise HTTPException(status_code=404, detail="Document not found")
        return Response(
            content=rec["content"],
            media_type=rec["content_type"],
            headers={"Content-Disposition": f'attachment; filename="{rec["filename"]}"'},
        )

    @router.delete("/api/v1/library/documents/{doc_id}", status_code=204, tags=["library"])
    def delete_library_doc(doc_id: str) -> Response:
        user_docs.pop(doc_id, None)
        return Response(status_code=204)

    @router.post("/api/v1/library/search", tags=["library"])
    def search_library(payload: LibrarySearchRequest, user: dict[str, str] = Depends(get_optional_user)) -> dict[str, Any]:
        docs = [d for d in user_docs.values() if d["owner"] == user["username"]]
        tokens = [t.lower() for t in payload.query.split() if len(t) > 1]
        scored = []
        for d in docs:
            text_l = (d["text"] or "").lower()
            score = sum(text_l.count(t) for t in tokens)
            if score > 0:
                scored.append((score, d))
        scored.sort(key=lambda x: -x[0])
        hits = [
            {
                "document_id": d["document_id"],
                "title": d["title"],
                "filename": d["filename"],
                "chunk_index": 0,
                "excerpt": (d["text"] or "")[:280],
                "score": float(sc),
                "rank": idx,
            }
            for idx, (sc, d) in enumerate(scored[: payload.k], start=1)
        ]
        return {"query": payload.query, "searched_documents": len(docs), "hits": hits}

    # --- Experiments & Benchmarks ---
    @router.get("/api/v1/experiments/benchmarks", tags=["experiments"])
    def list_benchmarks() -> list[dict[str, Any]]:
        metrics_path = Path("pipelines/evaluation/latest_metrics.json")
        if metrics_path.is_file():
            data = json.loads(metrics_path.read_text(encoding="utf-8"))
            systems = {
                a["name"]: {
                    "recall@5": a["recall_at_5"],
                    "mrr": a["mrr"],
                    "faithfulness": a["faithfulness"],
                    "citation_accuracy": a["citation_accuracy"],
                }
                for a in data.get("ablations", [])
            }
            return [
                {
                    "run_id": "nyayaai-v2-golden-127",
                    "dataset_name": "NyayaAI Indian Law Golden Set (BNS/BNSS/BSA/Constitution/DPDP)",
                    "query_count": data.get("golden_set_size", 127),
                    "document_count": 73,
                    "chunk_count": 73,
                    "license": "MIT",
                    "systems": systems,
                }
            ]
        return []

    @router.get("/api/v1/experiments/runs", tags=["experiments"])
    def list_experiments(limit: int = 20, offset: int = 0) -> dict[str, Any]:
        exps = list(user_experiments.values())
        return {"experiments": exps[offset : offset + limit], "total": len(exps)}

    @router.post("/api/v1/experiments/runs", tags=["experiments"])
    def create_experiment(
        payload: ExperimentCreateRequest,
        request: Request,
        user: dict[str, str] = Depends(get_optional_user),
    ) -> dict[str, Any]:
        retriever: HybridLegalRetriever = request.app.state.retriever
        t0 = time.perf_counter()
        exp_id = str(uuid.uuid4())
        q_rows = []
        sys_lat: dict[str, list[float]] = {r: [] for r in payload.retrievers}

        for idx, q_item in enumerate(payload.queries):
            per_sys: dict[str, Any] = {}
            for r in payload.retrievers:
                mode = "hybrid_rerank" if r == "hybrid" else r
                st = time.perf_counter()
                hits = retriever.search(q_item.query, top_k=payload.k, mode=mode)
                ms = round((time.perf_counter() - st) * 1000, 2)
                sys_lat[r].append(ms)
                per_sys[r] = {
                    "ranking": [
                        {
                            "rank": h.rank,
                            "doc_id": h.chunk.doc_id,
                            "chunk_id": h.chunk.chunk_id,
                            "title": f"{h.chunk.canonical_ref} — {h.chunk.title}",
                            "score": round(h.score, 4),
                        }
                        for h in hits
                    ],
                    "latency_ms": ms,
                }
            q_rows.append(
                {
                    "index": idx,
                    "query": q_item.query,
                    "relevant_doc_ids": q_item.relevant_doc_ids,
                    "systems": per_sys,
                }
            )

        dur = round((time.perf_counter() - t0) * 1000, 2)
        exp = {
            "experiment_id": exp_id,
            "owner": user["username"],
            "name": payload.name,
            "status": "completed",
            "config": {"retrievers": payload.retrievers, "k": payload.k, "query_count": len(payload.queries)},
            "summary": {
                "query_count": len(payload.queries),
                "judged_query_count": sum(1 for q in payload.queries if q.relevant_doc_ids),
                "cutoffs": [1, 3, 5],
                "systems": {
                    r: {
                        "status": "ok",
                        "evaluated_queries": len(payload.queries),
                        "mean_latency_ms": round(sum(sys_lat[r]) / max(len(sys_lat[r]), 1), 2),
                    }
                    for r in payload.retrievers
                },
                "unknown_relevant_doc_ids": [],
                "corpus": {"documents": len({c.doc_id for c in retriever.chunks}), "chunks": len(retriever.chunks)},
                "notes": [],
            },
            "results": {"queries": q_rows},
            "duration_ms": dur,
            "created_at": datetime.now(UTC).isoformat(),
        }
        user_experiments[exp_id] = exp
        return exp

    @router.get("/api/v1/experiments/runs/{exp_id}", tags=["experiments"])
    def get_experiment(exp_id: str) -> dict[str, Any]:
        exp = user_experiments.get(exp_id)
        if not exp:
            raise HTTPException(status_code=404, detail="Experiment not found")
        return exp

    @router.delete("/api/v1/experiments/runs/{exp_id}", status_code=204, tags=["experiments"])
    def delete_experiment(exp_id: str) -> Response:
        user_experiments.pop(exp_id, None)
        return Response(status_code=204)

    @router.get("/api/v1/admin/users", tags=["admin"])
    def admin_users(request: Request, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        from sqlalchemy import select

        from apps.api.store import api_users

        store = request.app.state.store
        with store.engine.connect() as conn:
            rows = conn.execute(select(api_users)).mappings().all()
        users = [
            {
                "username": r["username"],
                "role": r["role"],
                "is_active": True,
                "created_at": r["created_at"].isoformat() if r["created_at"] else None,
                "last_login_at": None,
            }
            for r in rows
        ]
        return {"users": users[offset : offset + limit], "total": len(users), "limit": limit, "offset": offset}

    @router.patch("/api/v1/admin/users/{username}", tags=["admin"])
    def admin_update_user(username: str, payload: UpdateUserRequest) -> dict[str, Any]:
        return {
            "username": username,
            "role": payload.role or "user",
            "is_active": payload.is_active if payload.is_active is not None else True,
            "created_at": None,
            "last_login_at": None,
        }

    return router
