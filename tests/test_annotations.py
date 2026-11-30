import json

import pytest

from radiant.annotations import (
    Annotation,
    load_annotations_jsonl,
    validate_annotation_source,
    write_annotations_jsonl,
)
from radiant.schema import LabelEvidence, StudentAttempt


def source_attempt() -> StudentAttempt:
    return StudentAttempt(
        task_id="fraction-1",
        attempt_id="attempt-1",
        prompt="Write an equivalent fraction.",
        final_answer="4/6",
        intermediate_work="I added 2 to the numerator and 3 to the denominator.",
    )


def valid_annotation(
    annotator_id: str = "reviewer-a",
    attempt_id: str = "attempt-1",
) -> Annotation:
    return Annotation(
        annotator_id=annotator_id,
        attempt_id=attempt_id,
        status="classifiable",
        labels=("fraction_equivalence_additive_rule",),
        label_evidence=(
            LabelEvidence(
                "fraction_equivalence_additive_rule",
                ("added 2 to the numerator and 3 to the denominator",),
            ),
        ),
        rationale="The work explicitly describes the additive transformation.",
    )


def test_classifiable_annotation_requires_evidence_for_each_label() -> None:
    with pytest.raises(ValueError, match="evidence for every label"):
        Annotation(
            annotator_id="reviewer-a",
            attempt_id="attempt-1",
            status="classifiable",
            labels=("label-a", "label-b"),
            label_evidence=(LabelEvidence("label-a", ("quoted work",)),),
            rationale="Rationale.",
        )


@pytest.mark.parametrize(
    "status",
    ["insufficient_evidence", "ambiguous", "out_of_scope"],
)
def test_non_classifiable_annotation_cannot_assign_diagnosis_labels(status: str) -> None:
    with pytest.raises(ValueError, match="must not include diagnosis labels"):
        Annotation(
            annotator_id="reviewer-a",
            attempt_id="attempt-1",
            status=status,
            labels=("misconception",),
            label_evidence=(LabelEvidence("misconception", ("work",)),),
            rationale="Rationale.",
        )


def test_non_classifiable_annotation_can_be_recorded_without_labels() -> None:
    annotation = Annotation(
        annotator_id="reviewer-a",
        attempt_id="attempt-1",
        status="insufficient_evidence",
        labels=(),
        label_evidence=(),
        rationale="Only a final answer was supplied.",
    )
    assert annotation.labels == ()


def test_annotation_source_validation_checks_attempt_and_exact_spans() -> None:
    annotation = valid_annotation()
    validate_annotation_source(annotation, source_attempt())


def test_annotation_source_validation_rejects_wrong_attempt() -> None:
    with pytest.raises(ValueError, match="must match"):
        validate_annotation_source(valid_annotation("reviewer-a", "wrong"), source_attempt())


def test_annotation_source_validation_rejects_untraceable_span() -> None:
    annotation = Annotation(
        annotator_id="reviewer-a",
        attempt_id="attempt-1",
        status="classifiable",
        labels=("label",),
        label_evidence=(LabelEvidence("label", ("not in source",)),),
        rationale="Rationale.",
    )
    with pytest.raises(ValueError, match="must occur in intermediate_work"):
        validate_annotation_source(annotation, source_attempt())


def test_annotation_jsonl_round_trip_preserves_independent_annotators(tmp_path) -> None:
    path = tmp_path / "annotations.jsonl"
    expected = [
        valid_annotation("reviewer-a"),
        valid_annotation("reviewer-b"),
    ]
    write_annotations_jsonl(expected, path)
    assert load_annotations_jsonl(path) == expected


def test_annotation_jsonl_rejects_duplicate_annotator_attempt_pair(tmp_path) -> None:
    path = tmp_path / "duplicate.jsonl"
    annotation = valid_annotation()
    write_annotations_jsonl([annotation], path)
    path.write_text(path.read_text(encoding="utf-8") + path.read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="duplicate annotation"):
        load_annotations_jsonl(path)


def test_annotation_jsonl_rejects_unknown_fields(tmp_path) -> None:
    path = tmp_path / "unknown.jsonl"
    record = {
        "annotator_id": "reviewer-a",
        "attempt_id": "attempt-1",
        "status": "insufficient_evidence",
        "labels": [],
        "label_evidence": [],
        "rationale": "Not enough work.",
        "hidden_model_prediction": "valid",
    }
    path.write_text(json.dumps(record) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unknown field"):
        load_annotations_jsonl(path)
