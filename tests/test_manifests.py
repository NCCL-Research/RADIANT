import json
from pathlib import Path

import pytest

from radiant.manifests import load_benchmark_manifest

MANIFEST = (
    Path(__file__).resolve().parents[1] / "data" / "pilot_casebook_manifest.json"
)


def test_pilot_manifest_matches_dataset_and_declares_unvalidated_status() -> None:
    manifest = load_benchmark_manifest(MANIFEST)
    assert manifest["record_count"] == 8
    assert manifest["status"] == "synthetic_author_draft"
    assert manifest["annotation"]["status"] == "not_annotated"
    assert manifest["provenance"]["contains_student_data"] is False


def test_manifest_rejects_record_count_mismatch(tmp_path) -> None:
    dataset = tmp_path / "cases.jsonl"
    dataset.write_text(
        '{"task_id":"t","attempt_id":"a","prompt":"p","final_answer":"f","intermediate_work":"w"}\n',
        encoding="utf-8",
    )
    manifest = {
        "manifest_schema_version": "1.0", "benchmark_id": "test",
        "benchmark_version": "0.1.0", "title": "Test",
        "status": "synthetic_author_draft", "data_file": "cases.jsonl",
        "record_count": 2,
        "provenance": {
            "kind": "researcher_authored_synthetic",
            "description": "Synthetic test fixture.", "contains_student_data": False,
        },
        "annotation": {
            "status": "not_annotated", "independent_review": "not_completed",
            "adjudication": "not_completed",
        },
        "scope": {
            "domains": ["algebra"], "intended_use": "Test manifest validation.",
            "not_validated_for": ["Performance claims"],
        },
        "limitations": ["Synthetic fixture."],
    }
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="record_count"):
        load_benchmark_manifest(path)


def test_manifest_rejects_parent_traversal(tmp_path) -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    manifest["data_file"] = "../outside.jsonl"
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="relative path"):
        load_benchmark_manifest(path, verify_dataset=False)


def test_manifest_rejects_false_annotation_status(tmp_path) -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    manifest["annotation"]["status"] = "independently_annotated"
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="annotation status"):
        load_benchmark_manifest(path, verify_dataset=False)


def test_manifest_rejects_unknown_fields(tmp_path) -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    manifest["model_accuracy"] = 1.0
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown manifest field"):
        load_benchmark_manifest(path, verify_dataset=False)
