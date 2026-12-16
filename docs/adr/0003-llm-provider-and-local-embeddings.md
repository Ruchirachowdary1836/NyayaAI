# ADR 0003: Provider-Agnostic LLM Layer and Local-First Embeddings

## Status
Accepted

## Context
Production deployments and local developer setups need flexibility across free-tier and hosted LLM providers (Groq, Gemini, OpenAI, Anthropic, Ollama) without vendor lock-in, while keeping embedding/reranking runnable without mandatory paid APIs or heavy GPU instances.

## Decision
- Implement a unified `LLMProvider` abstraction in `packages/agents/llm.py` configured via `LLM_PROVIDER` (`groq`, `gemini`, `openai`, `anthropic`, `ollama`, or `extractive` deterministic fallback). Default to `groq` / `gemini` (free-tier friendly) with automatic graceful fallback to grounded extractive synthesis when no API key is set in local/CI environments.
- Support local sentence-transformer embeddings (`BAAI/bge-m3` or `sentence-transformers/all-MiniLM-L6-v2`) when `sentence-transformers` is installed, and a fast, zero-API-cost scikit-learn TF-IDF + TruncatedSVD dense vector backend as the lightweight default so `docker compose up`, CI tests, and `make eval` run cleanly on modest CPU machines without paid keys.

## Consequences
- Zero-cost local execution and deterministic CI evaluation.
- Drop-in upgrade to GPU/API models via environment variables only.
