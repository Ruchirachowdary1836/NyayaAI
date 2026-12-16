# ADR 0001: Production Monorepo Upgrade & Legacy Migration Strategy

## Status
Accepted

## Context
NyayaAI began as a FastAPI + React/Vite evidence-first legal retrieval platform over the AILA 2019 corpus (`backend/`, `frontend/`, `evaluation/`). Upgrading it into a production multi-agent Indian-law RAG platform with verified citations, BNS/BNSS/BSA awareness, multilingual support, Next.js 15 web app, Celery workers, Prefect ingestion, MLflow training, and full MLOps observability requires a clean separation of concerns without breaking existing functionality.

## Decision
We adopt a layered monorepo layout:
- `packages/rag/` — Indian statute & judgment corpus, section-aware chunking, hybrid BM25 + dense retrieval with RRF, reranker, Redis/in-memory cache, prompt-injection sanitizer, and semantic/claim-level Citation Verifier.
- `packages/legal_kg/` — Legal Knowledge Graph (Acts, Sections, Amendments, Judgments, citation/supersession edges) and bidirectional IPC↔BNS, CrPC↔BNSS, IEA↔BSA Law Converter.
- `packages/agents/` — Stateful LangGraph multi-agent orchestrator with 5 specialist agents (Client Intake, Legal Research, Case Strategy, Legal Drafting, Compliance & Contract Review), Critic & Verifier nodes with bounded retries, legal calculators/tools, DOCX/PDF drafting exporter, and multilingual support (English, Hindi, Telugu).
- `apps/api/` — Production FastAPI server (REST + SSE streaming, JWT auth, rate limiting, PII-redacted logging, DPDP audit log, Prometheus `/metrics`, Langfuse tracing).
- `apps/worker/` — Celery workers backed by Redis for async ingestion, embedding, and drafting jobs.
- `apps/web/` — Next.js 15 (App Router, TypeScript, Tailwind CSS) landing page, authenticated workspace, Drafting Studio, Law Converter, Saved Matters, and Admin/MLOps Dashboard.
- `pipelines/` — Prefect ingestion flow (`pipelines/ingestion`), MLflow-tracked embedding & LoRA training (`pipelines/training`), and CI-gated golden-set evaluation (`pipelines/evaluation`).
- `infra/` — Dockerfiles, 10-service `docker-compose.yml`, Prometheus/Grafana dashboards, Evidently drift analysis, and GitHub Actions CI/CD.

Existing `backend/`, `evaluation/`, MIT `LICENSE`, and AILA 2019 CC BY 4.0 attribution are preserved during migration.

## Consequences
- Clean package boundaries allow independent unit testing (>= 70% coverage on `packages/rag` and `packages/agents`).
- Deployment can target Docker Compose locally or Vercel (`apps/web`) + Render/Fly/Railway (`apps/api`, `apps/worker`).
