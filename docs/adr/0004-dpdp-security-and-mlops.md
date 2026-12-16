# ADR 0004: DPDP Act 2023 Compliance, Security Controls, and MLOps Observability

## Status
Accepted

## Context
Legal queries frequently contain Personally Identifiable Information (PII) such as Aadhaar numbers, PAN numbers, phone numbers, email addresses, and client names. Under India's Digital Personal Data Protection (DPDP) Act 2023, platforms must minimize data retention, redact PII from operational logs, maintain audit trails, and defend against prompt injection in retrieved documents.

## Decision
- **PII Redaction**: All application logs and telemetry pass through a regex PII scrubber masking Aadhaar (`XXXX-XXXX-XXXX`), PAN (`[A-Z]{5}[0-9]{4}[A-Z]`), Indian mobile numbers, and emails.
- **Prompt-Injection Defense**: Retrieved corpus chunks and user-uploaded passages are sanitized to strip instruction-override patterns (`ignore previous instructions`, system-prompt delimiters, hidden role tags) before entering LLM prompts.
- **DPDP Controls**: Configurable retention policy (`DPDP_RETENTION_DAYS`), explicit user consent/disclaimer banner, audit log table, and user data export/deletion endpoints.
- **Observability**: Prometheus `/metrics` (request latency histograms, error counters, token usage, estimated cost, citation verification rates), Grafana dashboards, Langfuse span tracing per agent node, MLflow experiment/model registry, and Evidently query/retrieval drift reports.

## Consequences
- Enterprise-ready security posture aligned with Indian legal compliance expectations.
