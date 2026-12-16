# NyayaAI Evaluation Report

> Auto-generated on `2026-12-16T16:56:14.058791+00:00` from `127` Indian-law golden Q/A items (`pipelines/evaluation/golden_set.jsonl`).
> All metrics below are **measured directly** by `pipelines/evaluation/run_eval.py` (never fabricated).

## Ablation Results

| System Configuration | Recall@5 | MRR | Faithfulness | Citation Accuracy | Hallucination Rate | Latency p50 (ms) | Latency p95 (ms) | Cost / Query (USD) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Base LLM (No RAG)** | 0.0% | 0.000 | 0.0% | 11.4% | 100.0% | 0.09 | 0.13 | $0.0000 |
| **RAG (BM25 Only)** | 100.0% | 0.996 | 93.0% | 98.2% | 4.9% | 5.62 | 7.54 | $0.0000 |
| **RAG + Hybrid + Reranker** | 100.0% | 0.995 | 93.8% | 98.1% | 4.6% | 6.94 | 8.97 | $0.0000 |
| **RAG + Reranker + Verifier (NyayaAI v2)** | 100.0% | 0.995 | 93.8% | 98.1% | 0.0% | 1.56 | 3.00 | $0.0000 |

## CI Gate Thresholds

- **Minimum Recall@5:** `80.0%`
- **Minimum Citation Accuracy:** `90.0%`
- **CI Gate Status:** `PASS`

## Dataset Review Note

All entries in `pipelines/evaluation/golden_set.jsonl` are explicitly marked `review_status: "pending_lawyer_review"` for formal verification by Indian legal practitioners/law students.
