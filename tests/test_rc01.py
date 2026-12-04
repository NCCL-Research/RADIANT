import json
from pathlib import Path

import pytest

from radiant.rc01 import (
    build_prompt,
    load_targets,
    parse_prediction,
    score_predictions,
    validate_rc01_dataset,
)
from radiant.schema import Diagnosis

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "pilot_casebook_author_draft.jsonl"
TARGETS = ROOT / "data" / "rc01_author_provisional_targets.jsonl"


def test_rc01_preflight_covers_all_eight_cases_and_pair_types() -> None:
    attempts, targets = validate_rc01_dataset(DATASET, TARGETS)
    assert len(attempts) == 8
    assert len(targets) == 8
    by_pair = {item["pair_id"]: item["pair_type"] for item in targets}
    assert len(by_pair) == 4
    assert sum(value == "counterfactual" for value in by_pair.values()) == 3
    assert sum(value == "paraphrase" for value in by_pair.values()) == 1
    fraction_labels = {
        item["provisional_label"] for item in targets if item["pair_id"] == "FR-EQ-01"
    }
    assert fraction_labels == {"reasoning_valid"}


def test_prompt_does_not_leak_case_specific_target_or_pair_metadata() -> None:
    attempts, targets = validate_rc01_dataset(DATASET, TARGETS)
    attempt = attempts[0]
    prompt = build_prompt(attempt)
    target = next(item for item in targets if item["attempt_id"] == attempt.attempt_id)
    # The taxonomy is disclosed so the model can return a structured category;
    # the case's assigned target and pair identity must remain hidden.
    assert target["pair_id"] not in prompt
    assert target["attempt_id"] not in prompt
    assert "provisional_label" not in prompt
    assert "expected_abstention" not in prompt
    assert attempt.intermediate_work in prompt


def test_parse_prediction_accepts_valid_label_and_exact_evidence() -> None:
    attempts, _ = validate_rc01_dataset(DATASET, TARGETS)
    attempt = attempts[0]
    quote = "I multiplied the numerator and denominator by 2"
    payload = {
        "diagnosis_label": "reasoning_valid",
        "evidence_spans": [quote],
        "confidence": 0.91,
        "abstained": False,
        "reasoning_summary": "The same nonzero factor is applied to both terms.",
        "instructional_response": "Explain why multiplying by the same factor preserves the value.",
    }
    diagnosis, response = parse_prediction(json.dumps(payload), attempt)
    assert diagnosis.label == "reasoning_valid"
    assert diagnosis.evidence_spans == (quote,)
    assert response.startswith("Explain")


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"diagnosis_label": "made_up"}, "unsupported diagnosis"),
        ({"confidence": 1.2}, "between 0 and 1"),
        ({"confidence": True}, "must be a number"),
        ({"evidence_spans": ["not in the work"]}, "exact substrings"),
        ({"abstained": True}, "abstained outputs"),
        ({"diagnosis_label": None}, "classified outputs"),
        ({"extra": "field"}, "exactly"),
    ],
)
def test_parse_prediction_rejects_invalid_outputs(changes, message) -> None:
    attempts, _ = validate_rc01_dataset(DATASET, TARGETS)
    payload = {
        "diagnosis_label": "reasoning_valid",
        "evidence_spans": ["I multiplied the numerator and denominator by 2"],
        "confidence": 0.8,
        "abstained": False,
        "reasoning_summary": "Valid transformation.",
        "instructional_response": "Explain the factor.",
    }
    payload.update(changes)
    with pytest.raises(ValueError, match=message):
        parse_prediction(json.dumps(payload), attempts[0])


def test_abstention_requires_null_label_and_empty_evidence() -> None:
    attempts, _ = validate_rc01_dataset(DATASET, TARGETS)
    payload = {
        "diagnosis_label": None,
        "evidence_spans": [],
        "confidence": 0.6,
        "abstained": True,
        "reasoning_summary": "The answer is shown without enough working.",
        "instructional_response": "Can you show the steps you used?",
    }
    diagnosis, _ = parse_prediction(json.dumps(payload), attempts[3])
    assert diagnosis.abstained is True
    assert diagnosis.label is None


def test_arbitrary_changes_do_not_count_as_counterfactual_success() -> None:
    attempts, targets = validate_rc01_dataset(DATASET, TARGETS)
    predictions = {}
    for attempt in attempts:
        predictions[attempt.attempt_id] = {
            "diagnosis": Diagnosis(
                attempt_id=attempt.attempt_id,
                label="reasoning_valid",
                confidence=0.8,
                evidence_spans=("x",),
                abstained=False,
            )
        }
    metrics = score_predictions(attempts, targets, predictions)
    assert metrics["counterfactual_label_change_rate"] == 0.0
    assert metrics["strict_counterfactual_pair_success"] == 0.0
    assert metrics["paraphrase_invariance"] == 1.0
    assert metrics["strict_paraphrase_pair_success"] == 1.0


def test_pair_metrics_require_both_provisional_targets() -> None:
    attempts, targets = validate_rc01_dataset(DATASET, TARGETS)
    by_target = {item["attempt_id"]: item for item in targets}
    predictions = {}
    for attempt in attempts:
        target = by_target[attempt.attempt_id]
        if target["expected_abstention"]:
            diagnosis = Diagnosis(
                attempt_id=attempt.attempt_id,
                label=None,
                confidence=0.7,
                evidence_spans=(),
                abstained=True,
            )
        else:
            diagnosis = Diagnosis(
                attempt_id=attempt.attempt_id,
                label=target["provisional_label"],
                confidence=0.9,
                evidence_spans=(attempt.intermediate_work[:12],),
                abstained=False,
            )
        predictions[attempt.attempt_id] = {"diagnosis": diagnosis}
    metrics = score_predictions(attempts, targets, predictions)
    assert metrics["strict_counterfactual_pair_success"] == 1.0
    assert metrics["strict_paraphrase_pair_success"] == 1.0
    assert metrics["provisional_label_accuracy"] == 1.0
    assert metrics["appropriate_abstention"]["rate"] == 1.0
    assert metrics["inappropriate_abstention"]["rate"] == 0.0
    assert metrics["counterfactual_pairs_expected"] == 3
    assert metrics["paraphrase_pairs_expected"] == 1


def test_metrics_report_missing_predictions_instead_of_silently_counting_them() -> None:
    attempts, targets = validate_rc01_dataset(DATASET, TARGETS)
    metrics = score_predictions(attempts, targets, {})
    assert metrics["observations_expected"] == 8
    assert metrics["observations_scored"] == 0
    assert metrics["unparsed_or_failed"] == 8
    assert metrics["provisional_label_accuracy"] is None
    assert metrics["strict_counterfactual_pair_success"] is None
    assert metrics["paraphrase_invariance"] is None


def test_target_loader_rejects_duplicate_attempt_ids(tmp_path) -> None:
    path = tmp_path / "targets.jsonl"
    row = {
        "attempt_id": "a", "provisional_label": "reasoning_valid",
        "expected_abstention": False, "pair_id": "p", "pair_type": "counterfactual",
    }
    path.write_text(json.dumps(row) + "\n" + json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate target"):
        load_targets(path)
