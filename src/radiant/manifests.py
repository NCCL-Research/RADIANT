"""Versioned benchmark-manifest loading and integrity checks."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from radiant.datasets import load_attempts_jsonl

_FIELDS = {
    "manifest_schema_version", "benchmark_id", "benchmark_version", "title",
    "status", "data_file", "record_count", "provenance", "annotation",
    "scope", "limitations",
}


def load_benchmark_manifest(
    path: str | Path, *, verify_dataset: bool = True
) -> dict[str, Any]:
    """Load pilot metadata and optionally verify its referenced JSONL record count."""
    source = Path(path)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{source}: invalid JSON: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise TypeError("benchmark manifest must be a JSON object")
    unknown, missing = set(data) - _FIELDS, _FIELDS - set(data)
    if unknown:
        raise ValueError("unknown manifest field(s): " + ", ".join(sorted(unknown)))
    if missing:
        raise ValueError("missing manifest field(s): " + ", ".join(sorted(missing)))
    if data["manifest_schema_version"] != "1.0":
        raise ValueError("unsupported manifest_schema_version; expected '1.0'")
    for key in ("benchmark_id", "benchmark_version", "title", "status", "data_file"):
        if not isinstance(data[key], str) or not data[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    if data["status"] not in {
        "synthetic_author_draft", "researcher_curated",
        "independently_reviewed", "frozen",
    }:
        raise ValueError("unsupported benchmark status")
    count = data["record_count"]
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise ValueError("record_count must be a non-negative integer")
    relative = Path(data["data_file"])
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("data_file must be a relative path without parent traversal")

    provenance = data["provenance"]
    if not isinstance(provenance, dict) or set(provenance) != {
        "kind", "description", "contains_student_data"
    }:
        raise ValueError("provenance must contain kind, description, and contains_student_data")
    if provenance["kind"] != "researcher_authored_synthetic":
        raise ValueError("pilot provenance must identify researcher-authored synthetic data")
    if not isinstance(provenance["description"], str) or not provenance["description"].strip():
        raise ValueError("provenance description must be non-empty")
    if provenance["contains_student_data"] is not False:
        raise ValueError("synthetic pilot must explicitly declare no student data")

    annotation = data["annotation"]
    expected_annotation = {
        "status": "not_annotated",
        "independent_review": "not_completed",
        "adjudication": "not_completed",
    }
    if annotation != expected_annotation:
        raise ValueError("pilot annotation status must accurately remain uncompleted")

    scope = data["scope"]
    if not isinstance(scope, dict) or set(scope) != {
        "domains", "intended_use", "not_validated_for"
    }:
        raise ValueError("scope must contain domains, intended_use, and not_validated_for")
    for key in ("domains", "not_validated_for"):
        if not isinstance(scope[key], list) or any(
            not isinstance(item, str) or not item.strip() for item in scope[key]
        ):
            raise ValueError(f"scope.{key} must be an array of non-empty strings")
    if not isinstance(scope["intended_use"], str) or not scope["intended_use"].strip():
        raise ValueError("scope.intended_use must be non-empty")
    if not isinstance(data["limitations"], list) or any(
        not isinstance(item, str) or not item.strip() for item in data["limitations"]
    ):
        raise ValueError("limitations must be an array of non-empty strings")

    if verify_dataset:
        dataset = source.parent / relative
        if not dataset.is_file():
            raise FileNotFoundError(f"manifest dataset file does not exist: {dataset}")
        actual = len(load_attempts_jsonl(dataset))
        if actual != count:
            raise ValueError(f"manifest record_count is {count}, but dataset contains {actual}")
    return data
