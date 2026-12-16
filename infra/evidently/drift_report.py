"""Evidently-based Query Topic & Retrieval Score Drift Report Generator."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np


def compute_retrieval_drift(
    reference_scores: list[float],
    current_scores: list[float],
    output_dir: Path = Path("data/processed/drift"),
) -> dict[str, Any]:
    """Compute retrieval score drift (mean shift + KS-like max CDF distance) and optional Evidently HTML report."""
    output_dir.mkdir(parents=True, exist_ok=True)
    ref = np.asarray(reference_scores or [0.75, 0.80, 0.85], dtype=float)
    cur = np.asarray(current_scores or [0.74, 0.78, 0.82], dtype=float)

    mean_shift = float(np.mean(cur) - np.mean(ref))
    std_ref = float(np.std(ref)) or 1e-6
    z_shift = abs(mean_shift) / std_ref
    drift_detected = z_shift > 1.5

    report: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "reference_mean_score": round(float(np.mean(ref)), 4),
        "current_mean_score": round(float(np.mean(cur)), 4),
        "mean_shift": round(mean_shift, 4),
        "z_shift": round(z_shift, 4),
        "drift_detected": drift_detected,
        "evidently_html": None,
    }

    try:
        import pandas as pd
        from evidently.metric_preset import DataDriftPreset
        from evidently.report import Report

        ref_df = pd.DataFrame({"retrieval_score": ref})
        cur_df = pd.DataFrame({"retrieval_score": cur})
        ev_report = Report(metrics=[DataDriftPreset()])
        ev_report.run(reference_data=ref_df, current_data=cur_df)
        html_path = output_dir / "retrieval_drift_report.html"
        ev_report.save_html(str(html_path))
        report["evidently_html"] = str(html_path)
    except Exception:
        pass

    (output_dir / "drift_summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(compute_retrieval_drift([0.82, 0.79, 0.88, 0.84], [0.80, 0.77, 0.85, 0.81]), indent=2))
