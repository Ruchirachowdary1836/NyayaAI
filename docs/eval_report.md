# NyayaAI Evaluation Report

> Auto-generated on `2026-12-16T18:14:15.061640+00:00` from `461` Indian-law golden Q/A items (`pipelines/evaluation/golden_set.jsonl`).
> All metrics below are **measured directly** by `pipelines/evaluation/run_eval.py` (never fabricated).

## Ablation Results

| System Configuration | Recall@5 | MRR | Faithfulness | Citation Accuracy | Hallucination Rate | Latency p50 (ms) | Latency p95 (ms) | Cost / Query (USD) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Base LLM (No RAG)** | 0.0% | 0.000 | 0.0% | 13.6% | 100.0% | 0.11 | 0.16 | $0.0000 |
| **RAG (BM25 Only)** | 100.0% | 0.982 | 92.1% | 98.5% | 4.8% | 6.16 | 8.24 | $0.0000 |
| **RAG + Hybrid + Reranker** | 100.0% | 0.972 | 94.8% | 98.3% | 3.6% | 7.30 | 9.38 | $0.0000 |
| **RAG + Reranker + Verifier (NyayaAI v2)** | 100.0% | 0.972 | 94.8% | 98.3% | 0.0% | 1.48 | 2.87 | $0.0000 |

## CI Gate Thresholds

- **Minimum Recall@5:** `80.0%`
- **Minimum Citation Accuracy:** `90.0%`
- **CI Gate Status:** `PASS`

## Dataset Review Note

All entries in `pipelines/evaluation/golden_set.jsonl` are explicitly marked `review_status: "pending_lawyer_review"` for formal verification by Indian legal practitioners/law students.
