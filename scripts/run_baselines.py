"""Run transparent, deterministic diagnostic baselines on the v2 synthetic casebook.

These are deliberately simple comparison rules, not trained language models.
All scores are exploratory agreement with single-author provisional annotations.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

ABSTAIN = "__ABSTAIN__"


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    records = []
    with Path(path).open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if line.strip():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path}:{line_no}: invalid JSON") from exc
    return records


def reference_target(annotation: dict[str, Any]) -> str:
    status = annotation["annotation_status"]
    labels = annotation["labels"]
    if status != "classifiable":
        return ABSTAIN
    if len(labels) != 1:
        raise ValueError("v2 baseline requires one provisional label per classifiable attempt")
    return labels[0]


def evaluate(
    attempts: list[dict[str, Any]],
    annotations: list[dict[str, Any]],
) -> dict[str, Any]:
    ann_by_id = {item["attempt_id"]: item for item in annotations}
    if len(ann_by_id) != len(annotations):
        raise ValueError("duplicate provisional annotation attempt_id")
    if {item["attempt_id"] for item in attempts} != set(ann_by_id):
        raise ValueError("attempt and annotation IDs do not match exactly")

    targets = {key: reference_target(value) for key, value in ann_by_id.items()}
    systems = {
        "final_answer_only": lambda attempt: (
            "reasoning_valid" if attempt["final_answer"].strip() else ABSTAIN
        ),
        "always_abstain": lambda attempt: ABSTAIN,
    }
    results = {}
    for name, predict in systems.items():
        rows = []
        for attempt in attempts:
            observed = predict(attempt)
            expected = targets[attempt["attempt_id"]]
            rows.append({
                "attempt_id": attempt["attempt_id"],
                "reference_provisional": expected,
                "prediction": observed,
                "correct": observed == expected,
            })
        correct = sum(row["correct"] for row in rows)
        labels = sorted({row["reference_provisional"] for row in rows}
                        | {row["prediction"] for row in rows})
        confusion = {truth: {pred: 0 for pred in labels} for truth in labels}
        for row in rows:
            confusion[row["reference_provisional"]][row["prediction"]] += 1
        results[name] = {
            "n": len(rows),
            "correct": correct,
            "exploratory_provisional_agreement": correct / len(rows) if rows else None,
            "confusion_matrix": confusion,
            "failures": [row for row in rows if not row["correct"]],
            "per_case": rows,
        }
    return {
        "experiment_id": "RADIANT-BL-001",
        "benchmark": "benchmark_v2_synthetic_author_draft",
        "benchmark_n": len(attempts),
        "reference_provenance": "single_researcher_provisional_not_independent_or_adjudicated",
        "interpretation": (
            "Exploratory deterministic baseline agreement only. Not validated accuracy, "
            "not a learner study, and not an estimate of general model performance."
        ),
        "systems": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="data/benchmark_v2_synthetic_author_draft.jsonl")
    parser.add_argument("--annotations", default="data/benchmark_v2_author_provisional_annotations.jsonl")
    parser.add_argument("--output", default="results/baseline_v2.json")
    args = parser.parse_args()
    result = evaluate(read_jsonl(args.dataset), read_jsonl(args.annotations))
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "experiment_id": result["experiment_id"],
        "benchmark_n": result["benchmark_n"],
        "systems": {
            name: {
                "correct": item["correct"],
                "n": item["n"],
                "agreement": item["exploratory_provisional_agreement"],
                "failure_count": len(item["failures"]),
            }
            for name, item in result["systems"].items()
        },
        "output": str(destination),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
