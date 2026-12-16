# NyayaAI — Verified-Citation Multi-Agent Indian Legal Assistant

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![Next.js 15](https://img.shields.io/badge/Next.js-15-black.svg)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-orange.svg)](https://langchain-ai.github.io/langgraph/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**NyayaAI** is a production-grade, full-stack multi-agent RAG platform for Indian law that answers legal questions and drafts documents with **verified citations**. Every cited section number, constitutional article, and Supreme Court judgment is checked against the indexed corpus and Legal Knowledge Graph; unsupported or fabricated claims are flagged or blocked before reaching the user. NyayaAI is natively aware of India's 2023 criminal law reforms (**BNS, BNSS, BSA** with bidirectional **IPC / CrPC / Indian Evidence Act** mapping), supports **English, Hindi, and Telugu**, exports legal drafts to **DOCX and PDF**, and ships with a complete CI-gated evaluation harness and MLOps observability stack.

> **Mandatory Legal Disclaimer:** NyayaAI is strictly an informational and legal research assistant, **not formal legal advice** and not a substitute for an advocate enrolled with a Bar Council.

---

## Core Features

- **Verified-Citation RAG Engine (`packages/rag`)**:
  - Curated Indian legal corpus covering **BNS 2023, BNSS 2023, BSA 2023, Constitution of India, Indian Contract Act 1872, IT Act 2000, DPDP Act 2023, Consumer Protection Act 2019**, and landmark **Supreme Court judgments**.
  - Section-aware chunking preserving `Act`, `Chapter`, `Section`, `amendment_date`, and `jurisdiction` metadata.
  - Hybrid retrieval (**Okapi BM25 + local dense embeddings** with Reciprocal Rank Fusion `rrf_k=60`) + legal-aware **reranker** + metadata filtering (`jurisdiction`, `act`, `doc_type`, `year_from`, `year_to`) + Redis/LRU caching.
  - **Signature Citation Verifier**: extracts every section, article, case name (`X v. Y`), and passage marker (`[n]`), checks corpus + KG existence and claim entailment, outputs per-claim status (`verified` / `unsupported` / `not_found`), and renders interactive **citation chips with source popovers** in the UI.
- **Legal Knowledge Graph & Law Converter (`packages/legal_kg`)**:
  - Graph of `Act`, `Section`, `Amendment`, `Judgment`, and `CITES` / `SUPERSEDES` / `AMENDS` edges.
  - Bidirectional **IPC ↔ BNS**, **CrPC ↔ BNSS**, and **Indian Evidence Act ↔ BSA** converter exposed to agents and the `/converter` web page.
- **Stateful LangGraph Multi-Agent Orchestrator (`packages/agents`)**:
  - Orchestrator (`planner`) routes to 5 specialist agents: **Client Intake**, **Legal Research**, **Case Strategy**, **Legal Drafting**, and **Compliance & Contract Review**, followed by **Critic** and **Citation Verifier** nodes with a bounded retry loop.
  - Tools: `statute_lookup`, `case_search`, `law_converter`, `limitation_period_calculator`, `court_fee_estimator`, `template_filler`.
  - **Document Drafting Studio**: FIR (Section 173 BNSS), Legal Notice, Civil Plaint, Writ Petition (Art. 226/32), and Contract/DPDP Compliance Memo — exported as **DOCX** and **PDF**.
  - **SSE Live Streaming** showing step-by-step agent traces in the UI.
- **Multilingual & Voice**: English (`en`), Hindi (`hi`), and Telugu (`te`) script detection & translation, plus optional Whisper voice transcription (`/api/v1/voice/transcribe`).
- **Security & DPDP Act 2023 Compliance**: Rate limiting, prompt-injection sanitization on retrieved text, automatic PII redaction (Aadhaar, PAN, phone, email) in logs, audit logging, and **DPDP Section 11 (Data Export)** & **Section 12 (Data Erasure)** endpoints.
- **MLOps, Pipelines & CI-Gated Eval**: Prefect ingestion flow, DVC pipeline (`dvc.yaml`), MLflow embedding & LoRA fine-tuning jobs, Evidently retrieval drift reports, Prometheus `/metrics` + Grafana dashboard, Langfuse tracing, and 127-question golden-set eval harness.

---

## Architecture

```mermaid
flowchart LR
    Web["apps/web\nNext.js 15"] -->|REST + SSE| API["apps/api\nFastAPI"]
    API --> LG["packages/agents\nLangGraph 5-Agent Graph\n(Planner→Retriever→Specialist→Critic→Verifier)"]
    LG --> RAG["packages/rag\nBM25 + Dense + RRF + Reranker\n& Citation Verifier"]
    LG --> KG["packages/legal_kg\nIPC↔BNS / CrPC↔BNSS / IEA↔BSA"]
    API --> PG[(Postgres + pgvector)]
    API --> Redis[(Redis)]
    Worker["apps/worker\nCelery"] --> Redis
    Prefect["pipelines/ingestion\nPrefect Flow"] --> PG
    API --> Prom["Prometheus → Grafana"]
    API --> LF["Langfuse Traces"]
```

Full architecture details and ADRs live in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and [`docs/adr/`](docs/adr/).

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Web App (`apps/web`)** | Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, Lucide Icons |
| **API (`apps/api`)** | FastAPI, Python 3.11+, Pydantic v2, SQLAlchemy 2 Core, PyJWT, SSE Streaming |
| **Multi-Agent (`packages/agents`)** | LangGraph, Provider-Agnostic LLM (Groq, Gemini, OpenAI, Anthropic, Ollama, Extractive), `python-docx`, ReportLab |
| **RAG & KG (`packages/rag`, `packages/legal_kg`)** | Okapi BM25 (`rank-bm25`), Local Dense Embeddings (BGE-M3 / TF-IDF+SVD), RRF, Reranker, Citation Verifier |
| **Workers & Pipelines** | Celery + Redis, Prefect 3, DVC, MLflow, PEFT/LoRA, Evidently |
| **Observability & Storage** | PostgreSQL (`pgvector`), Redis, Prometheus, Grafana, Langfuse |
| **CI/CD & Deploy** | GitHub Actions (`ruff`, `mypy`, `pytest --cov`, eval gate, `tsc`, `next build`, Docker), Docker Compose, Vercel, Render |

---

## Repository Structure

```text
NyayaAI/
├── apps/
│   ├── web/              # Next.js 15 landing page + Chat, Law Converter, Drafting Studio, Matters, MLOps Admin
│   ├── api/              # FastAPI REST + SSE server, auth, Prometheus /metrics, Langfuse, DPDP endpoints
│   └── worker/           # Celery async ingestion, embedding, and drafting workers
├── packages/
│   ├── agents/           # LangGraph multi-agent graph, 5 specialist roles, tools, DOCX/PDF drafting, multilingual
│   ├── rag/              # Indian legal corpus, section-aware chunker, hybrid retriever, reranker, citation verifier
│   └── legal_kg/         # Statute/Judgment KG + bidirectional IPC↔BNS, CrPC↔BNSS, IEA↔BSA mappings
├── pipelines/
│   ├── ingestion/        # Prefect flow: fetch -> parse/OCR -> clean -> dedup -> validate -> chunk -> embed
│   ├── training/         # Embedding fine-tuning & LoRA SFT jobs tracked in MLflow
│   └── evaluation/       # 127-item golden_set.jsonl + CI-gated ablation harness -> docs/eval_report.md
├── infra/
│   ├── docker/           # api.Dockerfile, worker.Dockerfile, web.Dockerfile
│   ├── prometheus/       # Prometheus scrape config
│   ├── grafana/          # Provisioned datasource & NyayaAI MLOps dashboard JSON
│   └── evidently/        # Retrieval score drift report generator
├── docs/                 # ARCHITECTURE.md, eval_report.md, adr/0001..0004
├── tests/                # Unit & integration tests (>= 70% coverage on packages/rag & packages/agents)
├── docker-compose.yml    # Full 10-service local stack
├── dvc.yaml              # Reproducible DVC data/model/eval pipeline
├── render.yaml           # Render deployment Blueprint (api + worker + postgres)
├── vercel.json           # Vercel deployment config (apps/web)
└── .env.example          # Environment variables template
```

---

## Quickstart

### Option 1: Docker Compose (Full 10-Service Stack)

```bash
cp .env.example .env
docker compose up --build
```

Services started:
- **Web App**: http://localhost:3000 (Landing page, `/chat`, `/converter`, `/drafting`, `/matters`, `/admin`)
- **FastAPI Docs (Swagger)**: http://localhost:8000/docs
- **Prometheus**: http://localhost:9090 · **Grafana**: http://localhost:3002 (`admin` / `nyayaai-grafana`)
- **MLflow**: http://localhost:5000 · **Langfuse**: http://localhost:3001 · **Prefect**: http://localhost:4200
- **PostgreSQL (pgvector)**: `localhost:5432` · **Redis**: `localhost:6379`

### Option 2: Local Development (No Docker Required)

```bash
# 1. Python 3.11 virtual environment
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"

# 2. Run ingestion & start FastAPI server
python -m pipelines.ingestion.flow
uvicorn apps.api.main:app --reload --port 8000

# 3. Start Next.js 15 web app (in a second terminal)
cd apps/web && npm install && npm run dev
```

---

## Running Pipelines, Evaluation & Tests

```bash
# Ingestion pipeline (writes data/processed/legal_chunks.jsonl & corpus_manifest.json)
python -m pipelines.ingestion.flow

# CI-gated evaluation harness (generates docs/eval_report.md & latest_metrics.json)
python -m pipelines.evaluation.run_eval --ci-gate

# Embedding fine-tuning & LoRA SFT dry-run (add --full on GPU/Colab for PEFT training)
python -m pipelines.training.train_embeddings
python -m pipelines.training.train_lora

# Drift report
python -m infra.evidently.drift_report

# Full test suite with >= 70% coverage gate on packages/rag & packages/agents
pytest tests/ --cov=packages/rag --cov=packages/agents --cov=packages/legal_kg --cov-fail-under=70
```

Or simply use `make ingest`, `make eval`, `make train`, `make test`, `make lint`, `make typecheck`.

---

## Evaluation Results (Measured)

Measured automatically by `python -m pipelines.evaluation.run_eval --ci-gate` across **127 golden Indian-law Q/A items** (`pipelines/evaluation/golden_set.jsonl`, marked `pending_lawyer_review`). Full auto-generated report: [`docs/eval_report.md`](docs/eval_report.md).

| System Configuration | Recall@5 | MRR | Faithfulness | Citation Accuracy | Hallucination Rate | Latency p50 (ms) | Latency p95 (ms) | Cost / Query (USD) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Base LLM (No RAG)** | 0.0% | 0.000 | 0.0% | 11.4% | 100.0% | 0.09 | 0.13 | $0.0000 |
| **RAG (BM25 Only)** | 100.0% | 0.996 | 93.0% | 98.2% | 4.9% | 5.62 | 7.54 | $0.0000 |
| **RAG + Hybrid + Reranker** | 100.0% | 0.995 | 93.8% | 98.1% | 4.6% | 6.94 | 8.97 | $0.0000 |
| **RAG + Reranker + Verifier (NyayaAI v2)** | **100.0%** | **0.995** | **93.8%** | **98.1%** | **0.0%** | **1.56** | **3.00** | **$0.0000** |

---

## Environment Variables

See [`.env.example`](.env.example) for the complete annotated list. Key variables:

| Variable | Description | Default |
|---|---|---|
| `LLM_PROVIDER` | `groq`, `gemini`, `openai`, `anthropic`, `ollama`, or `extractive` | `groq` |
| `LLM_API_KEY` | API key for selected provider (optional; falls back to grounded extractive synthesis if unset) | empty |
| `DATABASE_URL` | PostgreSQL or SQLite connection URL | `sqlite:///data/processed/nyayaai_v2.db` |
| `REDIS_URL` | Redis URL for Celery & retrieval cache (falls back to in-memory LRU if unset) | empty |
| `JWT_SECRET_KEY` | Signing secret for JWT authentication | dev placeholder |
| `DPDP_RETENTION_DAYS` | Data retention window under DPDP Act 2023 | `90` |
| `NEXT_PUBLIC_API_BASE_URL` | FastAPI origin consumed by `apps/web` | `http://localhost:8000` |

---

## Deployment

- **Web (`apps/web`) -> Vercel**: Connect this repo in Vercel; [`vercel.json`](vercel.json) configures `rootDirectory: "apps/web"`. Set `NEXT_PUBLIC_API_BASE_URL` to your Render API URL.
- **API & Worker (`apps/api`, `apps/worker`) -> Render**: Deploy directly via [`render.yaml`](render.yaml) Blueprint (free-tier web service + managed Postgres).

---

## Limitations & Responsible AI

- **Not Legal Advice**: All responses and drafts are informational research aids and must be reviewed by a qualified Indian advocate prior to court filing or reliance.
- **Corpus Scope**: The built-in corpus covers core sections of BNS/BNSS/BSA 2023, Constitution, ICA, IT Act, DPDP Act, CPA 2019, and landmark SC judgments; state-specific amendments and local court rules require verification against official gazettes.
- **Golden Set Review**: Items in `pipelines/evaluation/golden_set.jsonl` are flagged `pending_lawyer_review` for ongoing domain-expert audit.

---

## Roadmap

- Expand statutory corpus to full bare acts (CPC, Companies Act 2013, IBC 2016, RERA, POSH Act) via scheduled Prefect ingestion.
- Add Neo4j optional backend for multi-hop High Court precedent citation graphs.
- Fine-tune open-weights Indian legal cross-encoder reranker on lawyer-reviewed feedback promotions.

---

## License & Credits

- **License**: MIT License — see [`LICENSE`](LICENSE).
- **Credits**: Preserves attribution to the original NyayaAI contributors and the **AILA 2019 Precedent & Statute Retrieval Task** dataset by Paheli Bhattacharya, Kripabandhu Ghosh, Saptarshi Ghosh, Arindam Pal, Parth Mehta, Arnab Bhattacharya, and Prasenjit Majumder ([CC BY 4.0](https://doi.org/10.5281/zenodo.4063986)).
