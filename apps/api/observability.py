"""Prometheus metrics, PII-redacted logging, and Langfuse agent tracing."""

from __future__ import annotations

import logging
from typing import Any

from packages.rag.sanitizer import redact_pii
from prometheus_client import Counter, Histogram

REQUEST_COUNT = Counter(
    "nyayaai_http_requests_total",
    "Total HTTP requests served by NyayaAI API",
    ["method", "path", "status"],
)
REQUEST_LATENCY = Histogram(
    "nyayaai_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 15.0),
)
AGENT_RUNS = Counter(
    "nyayaai_agent_runs_total",
    "Total LangGraph multi-agent executions",
    ["agent_role", "language", "verification_status"],
)
LLM_TOKENS = Counter(
    "nyayaai_llm_tokens_total",
    "Total LLM tokens consumed",
    ["provider", "kind"],
)
LLM_COST_USD = Counter(
    "nyayaai_llm_cost_usd_total",
    "Estimated LLM API cost in USD",
    ["provider"],
)
CITATION_ACCURACY = Histogram(
    "nyayaai_citation_accuracy",
    "Distribution of citation verification accuracy per response",
    buckets=(0.0, 0.25, 0.5, 0.75, 0.9, 1.0),
)


class PIIRedactingFilter(logging.Filter):
    """Automatically scrub Aadhaar, PAN, phone, and email PII from all log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_pii(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(redact_pii(a) if isinstance(a, str) else a for a in record.args)
            elif isinstance(record.args, dict):
                record.args = {
                    k: redact_pii(v) if isinstance(v, str) else v for k, v in record.args.items()
                }
        return True


def configure_observability_logging(level: str = "INFO") -> None:
    root = logging.getLogger("nyayaai")
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        handler.addFilter(PIIRedactingFilter())
        root.addHandler(handler)


class LangfuseTracer:
    """Thin wrapper around Langfuse SDK; gracefully no-ops when credentials are unset."""

    def __init__(self, public_key: str, secret_key: str, host: str) -> None:
        self._client = None
        if public_key and secret_key:
            try:
                from langfuse import Langfuse

                self._client = Langfuse(public_key=public_key, secret_key=secret_key, host=host)
            except Exception:
                self._client = None

    @property
    def enabled(self) -> bool:
        return self._client is not None

    def record_agent_run(self, user_id: str, result: dict[str, Any]) -> None:
        if self._client is None:
            return
        try:
            trace = self._client.trace(
                name="nyayaai_agent_query",
                user_id=user_id,
                input={"query": redact_pii(str(result.get("query", "")))},
                output={
                    "agent": result.get("selected_agent"),
                    "verification_status": result.get("verification", {}).get("overall_status"),
                    "citation_accuracy": result.get("verification", {}).get("citation_accuracy"),
                },
                metadata={
                    "language": result.get("language"),
                    "provider": result.get("provider"),
                    "model": result.get("model"),
                    "latency_ms": result.get("latency_ms"),
                    "cost_usd": result.get("cost_usd"),
                },
            )
            for step in result.get("trace", []):
                trace.span(
                    name=f"node:{step.get('node')}",
                    metadata={"agent": step.get("agent"), "duration_ms": step.get("duration_ms")},
                    output=step.get("detail"),
                )
        except Exception:
            pass
