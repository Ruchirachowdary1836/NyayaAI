# NyayaAI v2 — System Architecture

```mermaid
flowchart TB
    User["User (Web UI / EN, HI, TE / Voice)"] --> Web["apps/web (Next.js 15 App Router)"]
    Web -->|"REST + SSE Streaming"| API["apps/api (FastAPI, Python 3.11)"]

    subgraph Orchestration["packages/agents (LangGraph Stateful Multi-Agent Graph)"]
        Planner["Planner / Orchestrator"] --> RetrieverNode["Retriever Node"]
        RetrieverNode --> Specialist["5 Specialist Agents\n(Intake | Research | Strategy | Drafting | Compliance)"]
        Specialist --> Critic["Legal Critic Node"]
        Critic --> Verifier["Citation Verifier Node"]
        Verifier -->|"Bounded Retry if Unverified"| Specialist
    end

    API --> Planner

    subgraph Knowledge["packages/rag & packages/legal_kg"]
        Hybrid["Hybrid Retriever\n(BM25 + Dense + RRF + Reranker)"]
        KG["Legal Knowledge Graph\n(IPC->BNS, CrPC->BNSS, IEA->BSA)"]
        Sanitizer["Prompt-Injection Sanitizer & PII Redactor"]
        Cache["Redis / LRU Cache"]
    end

    RetrieverNode --> Hybrid
    RetrieverNode --> KG
    Hybrid --> Sanitizer
    Hybrid --> Cache
    Verifier --> KG

    subgraph Async["apps/worker & pipelines"]
        Worker["Celery Worker"]
        Prefect["Prefect Ingestion Flow"]
        MLflow["MLflow Training & Registry"]
        Eval["CI-Gated Golden-Set Eval Harness"]
    end

    API --> Redis[(Redis)]
    Worker --> Redis
    API --> PG[(PostgreSQL + pgvector)]
    Prefect --> PG
    API --> Prom["Prometheus /metrics"] --> Grafana["Grafana Dashboards"]
    API --> Langfuse["Langfuse Agent Traces"]
```

## Architecture Decision Records (ADRs)
- [ADR 0001: Monorepo Upgrade & Legacy Migration Strategy](adr/0001-monorepo-upgrade-architecture.md)
- [ADR 0002: Hybrid RAG, Section-Aware Chunking, and Citation Verification](adr/0002-citation-verification-and-rag.md)
- [ADR 0003: Provider-Agnostic LLM Layer & Local-First Embeddings](adr/0003-llm-provider-and-local-embeddings.md)
- [ADR 0004: DPDP Act 2023 Compliance, Security Controls & MLOps](adr/0004-dpdp-security-and-mlops.md)
