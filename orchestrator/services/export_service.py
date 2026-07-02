from __future__ import annotations

import csv
from pathlib import Path

import json
from orchestrator.models import RunResult


def export_run_to_csv(run: RunResult, custom_out_path: Path | None = None) -> Path:
    output_dirs = [Path("submission/outputs"), Path("data/output")]
    for output_dir in output_dirs:
        output_dir.mkdir(parents=True, exist_ok=True)

    output_path = custom_out_path or (output_dirs[0] / f"{run.run_id}.csv")
    if custom_out_path:
        custom_out_path.parent.mkdir(parents=True, exist_ok=True)
        
    latest_submission_path = output_dirs[1] / "submission.csv"

    ordered_results = sorted(run.results, key=lambda item: (-item.final_score, item.candidate_id))[:100]
    headers = ["candidate_id", "rank", "score", "reasoning"]

    if len(ordered_results) < 100:
        raise ValueError(
            f"Fewer than 100 candidates are available in the evaluation run. "
            f"Expected at least 100, got {len(ordered_results)}. Cannot generate valid submission."
        )

    for destination in (output_path, latest_submission_path):
        with destination.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(
                csv_file,
                fieldnames=headers,
            )
            writer.writeheader()
            for rank, result in enumerate(ordered_results, start=1):
                writer.writerow(
                    {
                        "candidate_id": result.candidate_id,
                        "rank": rank,
                        "score": f"{result.final_score:.4f}",
                        "reasoning": result.reason,
                    }
                )

    return output_path
