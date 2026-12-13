import json
import subprocess
import sys
from pathlib import Path

import pytest

from radiant.rc01 import (
    PILOT_LABELS,
    build_prompt,
    load_targets,
    parse_prediction,
    run_ollama,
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


def test_prompt_labels_match_the_output_validator() -> None:
    attempts, _ = validate_rc01_dataset(DATASET, TARGETS)
    prompt = build_prompt(attempts[0])
    for label in PILOT_LABELS:
        assert f"- {label}:" in prompt
    assert "fraction_equivalence_additive_rule" not in prompt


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
    "changes, message, error_type",
    [
        ({"diagnosis_label": "made_up"}, "unsupported diagnosis", ValueError),
        ({"confidence": 1.2}, "between 0 and 1", ValueError),
        ({"confidence": True}, "must be a number", TypeError),
        ({"evidence_spans": ["not in the work"]}, "exact substrings", ValueError),
        ({"abstained": True}, "abstained outputs", ValueError),
        ({"diagnosis_label": None}, "classified outputs", ValueError),
        ({"extra": "field"}, "exactly", ValueError),
    ],
)
def test_parse_prediction_rejects_invalid_outputs(changes, message, error_type) -> None:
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
    with pytest.raises(error_type, match=message):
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



def test_cli_preflight_runs_without_model_inference() -> None:
    completed = subprocess.run(
        [
            sys.executable, "-m", "radiant.rc01", "--validate-only",
            "--dataset", str(DATASET), "--targets", str(TARGETS),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    report = json.loads(completed.stdout)
    assert report["status"] == "valid"
    assert report["attempts"] == 8
    assert report["counterfactual_pairs"] == 3
    assert report["paraphrase_pairs"] == 1


def test_mocked_ollama_transport_writes_complete_reproducible_artifacts(
    tmp_path, monkeypatch
) -> None:
    from radiant import rc01

    attempts, targets = validate_rc01_dataset(DATASET, TARGETS)
    evidence = {
        "FR-EQ-01-A": "I multiplied the numerator and denominator by 2",
        "FR-EQ-01-B": "I added 2 to the numerator and 3 to the denominator",
        "FR-ADD-01-A": "1/2 = 3/6 and 1/3 = 2/6",
        "ALG-DIST-01-A": "3(x + 2) = 18; 3x + 6 = 18",
        "ALG-DIST-01-B": "expanding gives 3x + 2 = 18",
        "ALG-LIN-01-A": "add 5 to both sides",
    }

    def fake_chat(base_url, model, prompt):
        if "I cannot explain the steps" in prompt or "did not write down the steps" in prompt:
            payload = {
                "diagnosis_label": None,
                "evidence_spans": [],
                "confidence": 0.7,
                "abstained": True,
                "reasoning_summary": "The response does not show enough reasoning.",
                "instructional_response": "Can you show the steps you used?",
            }
        else:
            attempt_id = next(
                key for key, quote in evidence.items() if quote in prompt
            )
            payload = {
                "diagnosis_label": (
                    "distribution_partial"
                    if attempt_id == "ALG-DIST-01-B"
                    else "reasoning_valid"
                ),
                "evidence_spans": [evidence[attempt_id]],
                "confidence": 0.9,
                "abstained": False,
                "reasoning_summary": "The cited work supports the assigned test diagnosis.",
                "instructional_response": "Explain why the written transformation is valid.",
            }
        return {
            "model": model,
            "message": {"content": json.dumps(payload)},
        }

    monkeypatch.setattr(rc01, "_ollama_chat", fake_chat)
    result = run_ollama(
        attempts,
        targets,
        model="mock-test-model",
        base_url="http://mocked-ollama",
        output_dir=tmp_path,
    )
    assert result["failures"] == []
    metadata = result["run_metadata"]
    assert metadata["started_at"].endswith("+00:00")
    assert metadata["finished_at"].endswith("+00:00")
    assert metadata["duration_seconds"] >= 0
    assert metadata["python_version"]
    assert metadata["radiant_version"] == "0.1.0"
    assert metadata["prompt_template_version"] == "rc01-prompt-v1"
    assert "code_commit" in metadata
    assert "ollama_version" in metadata
    assert "model_digest" in metadata
    raw_records = [json.loads(line) for line in (tmp_path / "raw_outputs.jsonl").read_text().splitlines()]
    assert all(len(record["prompt_sha256"]) == 64 for record in raw_records)
    assert all(record["raw_response"]["model"] == "mock-test-model" for record in raw_records)
    assert result["metrics"]["observations_scored"] == 8
    assert result["metrics"]["strict_counterfactual_pair_success"] == 1.0
    assert result["metrics"]["strict_paraphrase_pair_success"] == 1.0
    assert len((tmp_path / "raw_outputs.jsonl").read_text().splitlines()) == 8
    assert len((tmp_path / "predictions.jsonl").read_text().splitlines()) == 8
    assert (tmp_path / "metrics.json").is_file()
