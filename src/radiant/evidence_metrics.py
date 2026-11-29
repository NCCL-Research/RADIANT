"""Exact, label-linked evidence-span evaluation for RADIANT.

This metric evaluates whether predicted evidence quotations match independently
annotated reference quotations for the same diagnosis label. Exact matching is
deliberately conservative: it does not score semantic support or partial overlap.
"""
from __future__ import annotations

from collections.abc import Sequence

from radiant.evaluation import validate_diagnosis_evidence
from radiant.schema import Diagnosis, StudentAttempt


def _reference_evidence(attempt: StudentAttempt) -> set[tuple[str, str]]:
    pairs: set[tuple[str, str]] = set()
    if attempt.reference_diagnoses:
        for item in attempt.reference_diagnoses:
            pairs.update((item.label, span) for span in item.evidence_spans)
    elif attempt.reference_label is not None:
        pairs.update(
            (attempt.reference_label, span)
            for span in attempt.reference_evidence_spans
        )
    return pairs


def _predicted_evidence(diagnosis: Diagnosis) -> set[tuple[str, str]]:
    pairs: set[tuple[str, str]] = set()
    if diagnosis.label_evidence:
        for item in diagnosis.label_evidence:
            pairs.update((item.label, span) for span in item.evidence_spans)
    elif len(diagnosis.normalized_labels) == 1:
        label = diagnosis.normalized_labels[0]
        pairs.update((label, span) for span in diagnosis.evidence_spans)
    return pairs


def evidence_span_metrics(
    attempts: Sequence[StudentAttempt],
    diagnoses: Sequence[Diagnosis],
) -> dict[str, int | float]:
    """Score exact (diagnosis label, evidence quotation) pairs.

    Every attempt must have exactly one corresponding diagnosis. Reference
    evidence comes from ReferenceDiagnosis records, or from the legacy
    reference_label/reference_evidence_spans fields. Predictions use
    label_evidence; legacy evidence_spans are attributed only when exactly
    one diagnosis label was predicted.

    Duplicate spans are treated as one unique quotation. A quotation is a
    true positive only when both its text and its associated label match.
    Abstentions and predictions without evidence contribute no predicted
    evidence pairs. This metric measures quotation agreement, not whether a
    quotation logically justifies a diagnosis.
    """
    if not attempts or not diagnoses:
        raise ValueError("attempts and diagnoses must not be empty")

    attempt_ids = [item.attempt_id for item in attempts]
    diagnosis_ids = [item.attempt_id for item in diagnoses]
    if len(attempt_ids) != len(set(attempt_ids)):
        raise ValueError("attempt IDs must be unique")
    if len(diagnosis_ids) != len(set(diagnosis_ids)):
        raise ValueError("diagnosis attempt IDs must be unique")
    if set(attempt_ids) != set(diagnosis_ids):
        raise ValueError("attempt and diagnosis IDs must match exactly")

    diagnosis_by_id = {item.attempt_id: item for item in diagnoses}
    true_pairs: set[tuple[str, str, str]] = set()
    predicted_pairs: set[tuple[str, str, str]] = set()

    for attempt in attempts:
        diagnosis = diagnosis_by_id[attempt.attempt_id]
        validate_diagnosis_evidence(attempt, diagnosis)
        reference_pairs = _reference_evidence(attempt)
        if not reference_pairs:
            raise ValueError(
                f"attempt {attempt.attempt_id!r} has no reference evidence spans"
            )
        true_pairs.update(
            (attempt.attempt_id, label, span)
            for label, span in reference_pairs
        )
        predicted_pairs.update(
            (attempt.attempt_id, label, span)
            for label, span in _predicted_evidence(diagnosis)
        )

    true_positive = len(true_pairs & predicted_pairs)
    false_positive = len(predicted_pairs - true_pairs)
    false_negative = len(true_pairs - predicted_pairs)
    precision = (
        true_positive / (true_positive + false_positive)
        if true_positive + false_positive
        else 0.0
    )
    recall = (
        true_positive / (true_positive + false_negative)
        if true_positive + false_negative
        else 0.0
    )
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )

    exact_attempts = 0
    for attempt in attempts:
        attempt_id = attempt.attempt_id
        reference = {
            pair for pair in true_pairs if pair[0] == attempt_id
        }
        predicted = {
            pair for pair in predicted_pairs if pair[0] == attempt_id
        }
        exact_attempts += reference == predicted

    return {
        "attempts": len(attempts),
        "true_positive": true_positive,
        "false_positive": false_positive,
        "false_negative": false_negative,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "exact_match_rate": exact_attempts / len(attempts),
    }
