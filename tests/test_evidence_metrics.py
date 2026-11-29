import pytest

from radiant.evidence_metrics import evidence_span_metrics
from radiant.schema import (
    Diagnosis,
    LabelEvidence,
    ReferenceDiagnosis,
    StudentAttempt,
)


def test_evidence_metrics_exact_label_and_span_match() -> None:
    attempt = StudentAttempt(
        "task-1",
        "attempt-1",
        "Simplify 2/4",
        "1/2",
        "I add the numerator and denominator: 2 + 4 = 6.",
        reference_diagnoses=(
            ReferenceDiagnosis("invalid_operation", ("2 + 4 = 6",)),
        ),
    )
    diagnosis = Diagnosis(
        "attempt-1",
        None,
        0.9,
        labels=("invalid_operation",),
        label_evidence=(
            LabelEvidence("invalid_operation", ("2 + 4 = 6",)),
        ),
    )

    result = evidence_span_metrics([attempt], [diagnosis])

    assert result == {
        "attempts": 1,
        "true_positive": 1,
        "false_positive": 0,
        "false_negative": 0,
        "precision": 1.0,
        "recall": 1.0,
        "f1": 1.0,
        "exact_match_rate": 1.0,
    }


def test_evidence_metrics_requires_both_label_and_span_to_match() -> None:
    attempt = StudentAttempt(
        "task-1",
        "attempt-1",
        "Prompt",
        "answer",
        "I add 2 and 4 to get 6.",
        reference_diagnoses=(
            ReferenceDiagnosis("invalid_operation", ("add 2 and 4",)),
        ),
    )
    diagnosis = Diagnosis(
        "attempt-1",
        None,
        0.8,
        labels=("unsupported_conclusion",),
        label_evidence=(
            LabelEvidence("unsupported_conclusion", ("add 2 and 4",)),
        ),
    )

    result = evidence_span_metrics([attempt], [diagnosis])

    assert result["true_positive"] == 0
    assert result["false_positive"] == 1
    assert result["false_negative"] == 1
    assert result["f1"] == 0.0
    assert result["exact_match_rate"] == 0.0


def test_evidence_metrics_penalizes_missing_predicted_evidence() -> None:
    attempt = StudentAttempt(
        "task-1",
        "attempt-1",
        "Prompt",
        "answer",
        "I divide by 2.",
        reference_label="valid_reasoning",
        reference_evidence_spans=("divide by 2",),
    )
    diagnosis = Diagnosis("attempt-1", "valid_reasoning", 0.7)

    result = evidence_span_metrics([attempt], [diagnosis])

    assert result["false_negative"] == 1
    assert result["recall"] == 0.0


def test_evidence_metrics_rejects_mismatched_attempt_sets() -> None:
    attempt = StudentAttempt("task-1", "attempt-1", "Prompt", "answer", "work")
    diagnosis = Diagnosis("different", None, None, abstained=True)

    with pytest.raises(ValueError, match="must match exactly"):
        evidence_span_metrics([attempt], [diagnosis])


def test_evidence_metrics_rejects_untraceable_predicted_span() -> None:
    attempt = StudentAttempt(
        "task-1", "attempt-1", "Prompt", "answer", "submitted work"
    )
    diagnosis = Diagnosis(
        "attempt-1",
        None,
        0.7,
        labels=("label",),
        label_evidence=(LabelEvidence("label", ("invented quotation",)),),
    )

    with pytest.raises(ValueError, match="must occur in intermediate_work"):
        evidence_span_metrics([attempt], [diagnosis])


def test_evidence_metrics_counts_abstention_as_missing_reference_evidence() -> None:
    attempt = StudentAttempt(
        "task-1",
        "attempt-1",
        "Prompt",
        "answer",
        "work contains the reasoning",
        reference_diagnoses=(
            ReferenceDiagnosis("valid_reasoning", ("the reasoning",)),
        ),
    )
    diagnosis = Diagnosis("attempt-1", None, None, abstained=True)

    result = evidence_span_metrics([attempt], [diagnosis])

    assert result["true_positive"] == 0
    assert result["false_positive"] == 0
    assert result["false_negative"] == 1
    assert result["recall"] == 0.0
    assert result["exact_match_rate"] == 0.0



def test_evidence_metrics_requires_reference_spans_for_every_attempt() -> None:
    attempt = StudentAttempt("task-1", "attempt-1", "Prompt", "answer", "work")
    diagnosis = Diagnosis("attempt-1", None, None, abstained=True)

    with pytest.raises(ValueError, match="has no reference evidence spans"):
        evidence_span_metrics([attempt], [diagnosis])
