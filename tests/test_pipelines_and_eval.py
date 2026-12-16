"""Tests for ingestion flow, golden-set evaluation harness, training dry-run, and drift report."""

from __future__ import annotations

from pathlib import Path

from infra.evidently.drift_report import compute_retrieval_drift
from pipelines.evaluation.generate_golden_set import write_golden_set
from pipelines.evaluation.run_eval import run_evaluation
from pipelines.ingestion.flow import run_ingestion_flow
from pipelines.training.train_embeddings import run_embedding_training
from pipelines.training.train_lora import run_lora_job


def test_ingestion_and_eval_pipelines(tmp_path: Path):
    ing = run_ingestion_flow(
        corpus_version="test-v1",
        raw_dir=str(tmp_path / "raw"),
        output_dir=str(tmp_path / "processed"),
    )
    assert ing["status"] == "completed"
    assert ing["chunks_indexed"] >= 45
    assert (tmp_path / "processed" / "corpus_manifest.json").is_file()

    golden_path = tmp_path / "golden.jsonl"
    count = write_golden_set(golden_path)
    assert count >= 100

    summary = run_evaluation(
        golden_path=golden_path,
        metrics_out=tmp_path / "metrics.json",
        report_out=tmp_path / "eval_report.md",
    )
    assert summary["ci_passed"] is True
    assert len(summary["ablations"]) == 4
    assert (tmp_path / "eval_report.md").is_file()

    emb = run_embedding_training(golden_path=golden_path, output_dir=tmp_path / "embedder")
    assert emb["corpus_chunks"] >= 45

    lora = run_lora_job(golden_path=golden_path, output_dir=tmp_path / "lora", dry_run=True)
    assert lora["samples"] == count

    drift = compute_retrieval_drift([0.85, 0.88, 0.90], [0.84, 0.87, 0.89], output_dir=tmp_path / "drift")
    assert drift["drift_detected"] is False
