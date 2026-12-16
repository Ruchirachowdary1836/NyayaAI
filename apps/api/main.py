"""NyayaAI v2 Production FastAPI Application — REST + SSE Streaming + MLOps + DPDP."""

from __future__ import annotations

import json
import logging
import time
from collections import defaultdict, deque
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import jwt
from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from packages.agents.drafting import (
    SUPPORTED_TEMPLATES,
    export_draft_docx,
    export_draft_pdf,
    render_draft_template,
)
from packages.agents.graph import SPECIALIST_ROLES, NyayaAgentGraph
from packages.agents.llm import LLMClient
from packages.agents.multilingual import (
    SUPPORTED_LANGUAGES,
    detect_language,
    transcribe_audio_whisper,
    translate_text,
)
from packages.agents.tools import court_fee_estimator, limitation_period_calculator
from packages.legal_kg.graph import get_default_kg
from packages.legal_kg.mappings import convert_law, list_mappings, search_mappings
from packages.rag.retriever import RetrievalFilters, get_default_retriever
from packages.rag.sanitizer import redact_pii
from packages.rag.verifier import CitationVerifier
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from apps.api.compat_v1 import _hit_to_v1, _retriever_status_map, build_compat_router
from apps.api.config import Settings, get_settings
from apps.api.flagship import router as flagship_router
from apps.api.frontier import router as frontier_router
from apps.api.observability import (
    AGENT_RUNS,
    CITATION_ACCURACY,
    LLM_COST_USD,
    LLM_TOKENS,
    REQUEST_COUNT,
    REQUEST_LATENCY,
    LangfuseTracer,
    configure_observability_logging,
)
from apps.api.schemas import (
    ChatRequest,
    CourtFeeRequest,
    DraftExportRequest,
    DraftRequest,
    FeedbackRequest,
    LimitationRequest,
    LoginRequest,
    MatterRequest,
    RegisterRequest,
    SearchRequest,
    TranslateRequest,
    VerifyRequest,
)
from apps.api.store import PlatformStore

settings: Settings = get_settings()
configure_observability_logging(settings.log_level)
logger = logging.getLogger("nyayaai.api")

_rate_buckets: dict[str, deque[float]] = defaultdict(deque)
_bearer = HTTPBearer(auto_error=False)

_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}


def _check_rate_limit(key: str, limit_per_minute: int) -> bool:
    now = time.monotonic()
    q = _rate_buckets[key]
    while q and now - q[0] > 60.0:
        q.popleft()
    if len(q) >= limit_per_minute:
        return False
    q.append(now)
    return True


def _create_token(username: str, role: str) -> str:
    exp = datetime.now(UTC) + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode(
        {"sub": username, "role": role, "exp": exp},
        settings.jwt_secret_key,
        algorithm="HS256",
    )


def get_optional_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> dict[str, str]:
    if creds is None:
        return {"username": "guest", "role": "user"}
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret_key, algorithms=["HS256"])
        return {"username": str(payload.get("sub", "guest")), "role": str(payload.get("role", "user"))}
    except jwt.PyJWTError as err:
        raise HTTPException(status_code=401, detail="Invalid or expired bearer token") from err


def create_app(database_url: str | None = None) -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Production Indian-law multi-agent RAG assistant with verified citations, "
            "BNS/BNSS/BSA Legal Knowledge Graph, multilingual support (English, Hindi, Telugu), "
            "document drafting studio (DOCX/PDF), and full MLOps observability."
        ),
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    store = PlatformStore(database_url or settings.database_url)
    if settings.initial_admin_username and settings.initial_admin_password:
        try:
            store.create_user(
                settings.initial_admin_username,
                f"{settings.initial_admin_username}@nyayaai.local",
                settings.initial_admin_password,
                role="admin",
            )
            logger.info("Bootstrapped initial admin user=%s", settings.initial_admin_username)
        except ValueError:
            pass  # Admin user already exists
    retriever = get_default_retriever()
    llm = LLMClient(
        provider=settings.llm_provider,
        model=settings.llm_model or None,
        api_key=settings.llm_api_key or None,
        base_url=settings.llm_base_url or None,
    )
    agent_graph = NyayaAgentGraph(retriever=retriever, llm=llm)
    verifier = CitationVerifier(retriever.chunks)
    tracer = LangfuseTracer(
        settings.langfuse_public_key, settings.langfuse_secret_key, settings.langfuse_host
    )

    app.state.store = store
    app.state.retriever = retriever
    app.state.agent_graph = agent_graph
    app.state.verifier = verifier
    app.state.tracer = tracer

    @app.middleware("http")
    async def observability_and_security(request: Request, call_next):
        client_ip = request.client.host if request.client else "unknown"
        path = request.url.path
        if path not in {"/health", "/ready", "/metrics"}:
            if not _check_rate_limit(client_ip, settings.rate_limit_per_minute):
                return Response(
                    content=json.dumps({"detail": "Rate limit exceeded"}),
                    status_code=429,
                    media_type="application/json",
                )
        started = time.perf_counter()
        response = await call_next(request)
        elapsed = time.perf_counter() - started
        REQUEST_COUNT.labels(request.method, path, str(response.status_code)).inc()
        REQUEST_LATENCY.labels(request.method, path).observe(elapsed)
        for k, v in _SECURITY_HEADERS.items():
            response.headers.setdefault(k, v)
        logger.info("method=%s path=%s status=%s ms=%.1f", request.method, path, response.status_code, elapsed * 1000)
        return response

    # --- Health & Metrics ---
    @app.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": settings.app_version}

    @app.get("/ready", tags=["system"])
    def ready() -> dict[str, Any]:
        kg = get_default_kg()
        doc_count = len({c.doc_id for c in retriever.chunks})
        chunk_count = len(retriever.chunks)
        return {
            "status": "ready",
            "database": "ok",
            "corpus_version": settings.corpus_version,
            "corpus_documents": doc_count,
            "corpus_chunks": chunk_count,
            "chunks_indexed": chunk_count,
            "available_retrievers": ["bm25", "dense", "hybrid"],
            "retrievers": _retriever_status_map(retriever),
            "generation_configured": True,
            "generation_provider": llm.provider,
            "generation_model": llm.model,
            "kg_stats": kg.stats(),
            "cache_backend": retriever.cache.backend,
            "llm_provider": llm.provider,
            "llm_remote_configured": llm.is_remote_configured,
            "langfuse_enabled": tracer.enabled,
        }

    @app.get("/metrics", tags=["observability"])
    def metrics() -> Response:
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    # --- Auth ---
    @app.post("/api/v1/auth/register", tags=["auth"])
    def register(payload: RegisterRequest, request: Request) -> dict[str, Any]:
        email = payload.email.strip() or f"{payload.username}@nyayaai.local"
        try:
            user = store.create_user(payload.username, email, payload.password)
        except ValueError as err:
            raise HTTPException(status_code=409, detail=str(err)) from err
        token = _create_token(user["username"], user["role"])
        store.log_audit(user["username"], "register", "user", request.client.host if request.client else "")
        return {
            "access_token": token,
            "token_type": "bearer",
            "username": user["username"],
            "role": user["role"],
            "expires_in": settings.jwt_expire_minutes * 60,
            "user": user,
        }

    @app.post("/api/v1/auth/login", tags=["auth"])
    @app.post("/api/v1/auth/token", tags=["auth"])
    def login(payload: LoginRequest, request: Request) -> dict[str, Any]:
        user = store.authenticate_user(payload.username, payload.password)
        if user is None:
            raise HTTPException(status_code=401, detail="Invalid username or password")
        token = _create_token(user["username"], user["role"])
        store.log_audit(user["username"], "login", "auth", request.client.host if request.client else "")
        return {
            "access_token": token,
            "token_type": "bearer",
            "username": user["username"],
            "role": user["role"],
            "expires_in": settings.jwt_expire_minutes * 60,
            "user": user,
        }

    @app.get("/api/v1/auth/me", tags=["auth"])
    def me(user: dict[str, str] = Depends(get_optional_user)) -> dict[str, Any]:
        return {
            "username": user["username"],
            "role": user["role"],
            "is_active": True,
            "created_at": datetime.now(UTC).isoformat(),
            "last_login_at": datetime.now(UTC).isoformat(),
        }

    # --- Multi-Agent Chat (Sync + SSE Streaming) ---
    @app.get("/api/v1/agents", tags=["agents"])
    def list_agents() -> dict[str, Any]:
        return {"agents": SPECIALIST_ROLES, "languages": SUPPORTED_LANGUAGES}

    @app.post("/api/v1/chat", tags=["agents"])
    async def chat(payload: ChatRequest, user: dict[str, str] = Depends(get_optional_user)) -> dict[str, Any]:
        filters = {
            k: v
            for k, v in {
                "jurisdiction": payload.jurisdiction,
                "act": payload.act,
                "doc_type": payload.doc_type,
                "year_from": payload.year_from,
                "year_to": payload.year_to,
            }.items()
            if v is not None
        }
        result = await agent_graph.run(
            payload.query,
            language=payload.language,
            agent_role=payload.agent_role,
            filters=filters,
        )
        ver = result["verification"]
        AGENT_RUNS.labels(result["selected_agent"], result["language"], ver["overall_status"]).inc()
        LLM_TOKENS.labels(result["provider"], "prompt").inc(result["prompt_tokens"])
        LLM_TOKENS.labels(result["provider"], "completion").inc(result["completion_tokens"])
        LLM_COST_USD.labels(result["provider"]).inc(result["cost_usd"])
        CITATION_ACCURACY.observe(ver["citation_accuracy"])
        tracer.record_agent_run(user["username"], result)

        session = store.save_session(
            owner=user["username"],
            title=redact_pii(payload.query)[:90],
            agent_role=result["selected_agent"],
            language=result["language"],
            messages=[{"role": "user", "content": payload.query}, {"role": "assistant", "content": result["answer"]}],
            session_id=payload.session_id,
        )
        result["session_id"] = session["session_id"]
        return result

    @app.post("/api/v1/chat/stream", tags=["agents"])
    async def chat_stream(
        payload: ChatRequest, user: dict[str, str] = Depends(get_optional_user)
    ) -> StreamingResponse:
        filters = {
            k: v
            for k, v in {
                "jurisdiction": payload.jurisdiction,
                "act": payload.act,
                "doc_type": payload.doc_type,
                "year_from": payload.year_from,
                "year_to": payload.year_to,
            }.items()
            if v is not None
        }

        async def event_stream() -> AsyncIterator[str]:
            async for event_name, data in agent_graph.stream(
                payload.query,
                language=payload.language,
                agent_role=payload.agent_role,
                filters=filters,
            ):
                if event_name == "complete":
                    ver = data["verification"]
                    AGENT_RUNS.labels(data["selected_agent"], data["language"], ver["overall_status"]).inc()
                    CITATION_ACCURACY.observe(ver["citation_accuracy"])
                    tracer.record_agent_run(user["username"], data)
                yield f"event: {event_name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    # --- RAG Search & Citation Verifier ---
    @app.post("/api/v1/search", tags=["rag"])
    def rag_search(payload: SearchRequest) -> dict[str, Any]:
        started = time.perf_counter()
        requested_retriever = (payload.retriever or payload.mode or "hybrid_rerank").lower()
        internal_mode = "hybrid_rerank" if requested_retriever in {"hybrid", "hybrid_rerank"} else requested_retriever
        if internal_mode not in {"bm25", "dense", "hybrid_rerank"}:
            internal_mode = "hybrid_rerank"
        k_val = payload.k or payload.top_k or 10
        filters = RetrievalFilters(
            jurisdiction=payload.jurisdiction or payload.court,
            act=payload.act,
            doc_type=payload.doc_type or payload.document_type,
            year_from=payload.year_from,
            year_to=payload.year_to,
        )
        hits = retriever.search(payload.query, top_k=k_val, mode=internal_mode, filters=filters)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        v1_hits = [_hit_to_v1(h) for h in hits]
        v1_retriever = "hybrid" if internal_mode == "hybrid_rerank" else internal_mode
        return {
            "query": payload.query,
            "mode": internal_mode,
            "retriever": v1_retriever,
            "count": len(v1_hits),
            "hits": v1_hits,
            "results": v1_hits,
            "corpus_available": True,
            "page": payload.page,
            "page_size": k_val,
            "total": len(v1_hits),
            "total_is_capped": False,
            "latency_ms": elapsed_ms,
            "filters": {
                "document_type": payload.doc_type or payload.document_type,
                "court": payload.jurisdiction or payload.court,
                "year_from": payload.year_from,
                "year_to": payload.year_to,
            },
        }

    @app.post("/api/v1/verify", tags=["rag"])
    def verify_citations(payload: VerifyRequest) -> dict[str, Any]:
        passages = retriever.search(payload.query or payload.answer, top_k=5, mode="hybrid_rerank")
        report = verifier.verify(payload.answer, passages)
        return report.to_dict()

    # --- Legal Knowledge Graph & Law Converter ---
    @app.get("/api/v1/kg/convert", tags=["legal_kg"])
    def kg_convert(
        act: str = Query(..., description="IPC, BNS, CrPC, BNSS, IEA, or BSA"),
        section: str = Query(..., description="Section number e.g. 302, 420, 498A, 154, 65B"),
    ) -> dict[str, Any]:
        matches = convert_law(act, section)
        return {"act": act, "section": section, "count": len(matches), "mappings": [m.to_dict() for m in matches]}

    @app.get("/api/v1/kg/search", tags=["legal_kg"])
    def kg_search(q: str = Query(default=""), act: str | None = Query(default=None)) -> dict[str, Any]:
        matches = search_mappings(q, act_filter=act) if q.strip() else list_mappings(act_filter=act)
        return {"query": q, "count": len(matches), "mappings": [m.to_dict() for m in matches]}

    @app.get("/api/v1/kg/graph", tags=["legal_kg"])
    def kg_graph(act: str | None = Query(default=None)) -> dict[str, Any]:
        return get_default_kg().export_subgraph(act_short=act)

    # --- Legal Domain Tools ---
    @app.post("/api/v1/tools/limitation", tags=["tools"])
    def calc_limitation(payload: LimitationRequest) -> dict[str, Any]:
        return limitation_period_calculator(payload.matter_type, payload.cause_of_action_date)

    @app.post("/api/v1/tools/court-fee", tags=["tools"])
    def calc_court_fee(payload: CourtFeeRequest) -> dict[str, Any]:
        return court_fee_estimator(payload.claim_amount_inr, payload.forum, payload.state)

    # --- Document Drafting Studio ---
    @app.get("/api/v1/drafts/templates", tags=["drafting"])
    def list_templates() -> dict[str, Any]:
        return {"templates": SUPPORTED_TEMPLATES}

    @app.post("/api/v1/drafts/generate", tags=["drafting"])
    def generate_draft(payload: DraftRequest) -> dict[str, str]:
        return render_draft_template(payload.template_type, payload.fields)

    @app.post("/api/v1/drafts/export", tags=["drafting"])
    def export_draft(payload: DraftExportRequest) -> Response:
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in payload.title)[:60] or "nyayaai_draft"
        if payload.format == "docx":
            data = export_draft_docx(payload.title, payload.content)
            return Response(
                content=data,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": f'attachment; filename="{safe_name}.docx"'},
            )
        data = export_draft_pdf(payload.title, payload.content)
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}.pdf"'},
        )

    # --- Multilingual & Voice ---
    @app.post("/api/v1/translate", tags=["multilingual"])
    async def translate(payload: TranslateRequest) -> dict[str, str]:
        src = payload.source_lang or detect_language(payload.text)
        translated = await translate_text(payload.text, src, payload.target_lang, llm=llm)
        return {"source_lang": src, "target_lang": payload.target_lang, "translated_text": translated}

    @app.post("/api/v1/voice/transcribe", tags=["multilingual"])
    async def voice_transcribe(file: UploadFile = File(...), language: str | None = Query(default=None)) -> dict[str, Any]:
        audio = await file.read()
        return await transcribe_audio_whisper(audio, filename=file.filename or "audio.wav", language=language)

    # --- Sessions, Saved Matters, Feedback Loop ---
    @app.get("/api/v1/sessions", tags=["workspace"])
    def get_sessions(user: dict[str, str] = Depends(get_optional_user)) -> dict[str, Any]:
        return {"sessions": store.list_sessions(user["username"])}

    @app.get("/api/v1/matters", tags=["workspace"])
    def get_matters(user: dict[str, str] = Depends(get_optional_user)) -> dict[str, Any]:
        return {"matters": store.list_matters(user["username"])}

    @app.post("/api/v1/matters", tags=["workspace"])
    def add_matter(payload: MatterRequest, user: dict[str, str] = Depends(get_optional_user)) -> dict[str, Any]:
        return store.create_matter(user["username"], payload.title, payload.category, payload.notes, payload.citations)

    @app.post("/api/v1/feedback", tags=["feedback"])
    def submit_feedback(payload: FeedbackRequest, user: dict[str, str] = Depends(get_optional_user)) -> dict[str, Any]:
        return store.add_feedback(user["username"], payload.query, payload.answer_excerpt, payload.rating, payload.comment)

    @app.get("/api/v1/feedback", tags=["feedback"])
    def get_feedback() -> dict[str, Any]:
        return {"items": store.list_feedback()}

    @app.post("/api/v1/feedback/{feedback_id}/promote", tags=["feedback"])
    def promote_feedback(feedback_id: str) -> dict[str, Any]:
        item = store.mark_feedback_promoted(feedback_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Feedback item not found")
        # Append promoted feedback item to pending review queue in evaluation directory
        queue_path = Path("pipelines/evaluation/promoted_feedback.jsonl")
        queue_path.parent.mkdir(parents=True, exist_ok=True)
        with queue_path.open("a", encoding="utf-8") as fh:
            fh.write(
                json.dumps(
                    {
                        "id": f"fb_{feedback_id[:8]}",
                        "question": item["query"],
                        "expected_sections": [],
                        "review_status": "pending_lawyer_review",
                        "source_feedback_rating": item["rating"],
                        "comment": item["comment"],
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
        return {"promoted": True, "feedback_id": feedback_id, "queue_path": str(queue_path)}

    # --- DPDP Data Principal Rights ---
    @app.get("/api/v1/dpdp/export", tags=["dpdp"])
    def dpdp_export(user: dict[str, str] = Depends(get_optional_user)) -> dict[str, Any]:
        store.log_audit(user["username"], "dpdp_export", "user_data")
        return {
            "dpdp_section": "Section 11, DPDP Act 2023",
            "retention_days": settings.dpdp_retention_days,
            **store.export_user_data(user["username"]),
        }

    @app.delete("/api/v1/dpdp/erase", tags=["dpdp"])
    def dpdp_erase(user: dict[str, str] = Depends(get_optional_user)) -> dict[str, Any]:
        store.log_audit(user["username"], "dpdp_erase", "user_data")
        return {"dpdp_section": "Section 12, DPDP Act 2023", **store.erase_user_data(user["username"])}

    # --- Admin / MLOps Dashboard ---
    @app.get("/api/v1/admin/overview", tags=["admin"])
    def admin_overview() -> dict[str, Any]:
        eval_summary_path = Path("pipelines/evaluation/latest_metrics.json")
        eval_metrics = json.loads(eval_summary_path.read_text(encoding="utf-8")) if eval_summary_path.is_file() else {}
        doc_count = len({c.doc_id for c in retriever.chunks})
        chunk_count = len(retriever.chunks)
        fb = store.list_feedback(limit=50)
        return {
            "corpus_version": settings.corpus_version,
            "corpus_documents": doc_count,
            "corpus_chunks": chunk_count,
            "chunks_indexed": chunk_count,
            "experiment_runs": 1,
            "benchmark_runs": 1,
            "users": 1,
            "active_users": 1,
            "users_active_last_7_days": 1,
            "uploaded_documents": {"ready": 0},
            "uploaded_bytes": 0,
            "feedback": {
                "up": sum(1 for item in fb if item["rating"] == "up"),
                "down": sum(1 for item in fb if item["rating"] == "down"),
            },
            "usage_last_24h": [],
            "usage_last_7d": [],
            "retrievers": _retriever_status_map(retriever),
            "ingestion": {"corpus_version": settings.corpus_version, "documents": doc_count, "chunks": chunk_count},
            "system": {"provider": llm.provider, "model": llm.model, "configured": True},
            "kg_stats": get_default_kg().stats(),
            "cache_backend": retriever.cache.backend,
            "llm_provider": llm.provider,
            "llm_model": llm.model,
            "dpdp_retention_days": settings.dpdp_retention_days,
            "ingestion_runs": store.list_ingestion_runs(),
            "feedback_queue": fb[:25],
            "eval_metrics": eval_metrics,
        }

    app.include_router(build_compat_router(get_optional_user))
    app.include_router(flagship_router)
    app.include_router(frontier_router)

    return app


app = create_app()
