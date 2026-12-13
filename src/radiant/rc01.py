"""RADIANT-RC01: controlled counterfactual pilot runner.

The runner keeps provisional author targets separate from learner-facing prompts.
It supports local Ollama chat inference and records raw responses before scoring.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import time
from datetime import datetime, timezone
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from radiant.casebook_validation import validate_contrast_groups
from radiant.datasets import load_attempts_jsonl
from radiant import __version__ as RADIANT_VERSION
from radiant.schema import Diagnosis, StudentAttempt

PILOT_LABEL_DESCRIPTIONS = {
    "reasoning_valid": (
        "visible steps are mathematically valid and support the answer"
    ),
    "distribution_partial": (
        "a multiplier is applied to only one term when expanding a product over a sum"
    ),
}
PILOT_LABELS = frozenset(PILOT_LABEL_DESCRIPTIONS)
ABSTAIN_LABEL = "__ABSTAIN__"
PROMPT_TEMPLATE_VERSION = "rc01-prompt-v1"


def load_targets(path: str | Path) -> list[dict[str, Any]]:
    """Load the explicitly provisional, researcher-authored RC01 target file."""
    targets: list[dict[str, Any]] = []
    seen: set[str] = set()
    with Path(path).open("r", encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc.msg}") from exc
            required = {
                "attempt_id", "provisional_label", "expected_abstention", "pair_id", "pair_type"
            }
            if not isinstance(item, dict) or set(item) != required:
                raise ValueError(f"{path}:{line_no}: target must contain exactly {sorted(required)}")
            attempt_id = item["attempt_id"]
            label = item["provisional_label"]
            abstain = item["expected_abstention"]
            pair_id = item["pair_id"]
            pair_type = item["pair_type"]
            if not isinstance(attempt_id, str) or not attempt_id.strip():
                raise ValueError(f"{path}:{line_no}: attempt_id must be non-empty")
            if attempt_id in seen:
                raise ValueError(f"{path}:{line_no}: duplicate target for {attempt_id!r}")
            if label is not None and (
                not isinstance(label, str) or label not in PILOT_LABELS
            ):
                raise ValueError(f"{path}:{line_no}: unsupported provisional label {label!r}")
            if not isinstance(abstain, bool) or (abstain != (label is None)):
                raise ValueError(f"{path}:{line_no}: abstention and provisional label disagree")
            if not isinstance(pair_id, str) or not pair_id.strip():
                raise ValueError(f"{path}:{line_no}: pair_id must be non-empty")
            if not isinstance(pair_type, str) or pair_type not in {"counterfactual", "paraphrase"}:
                raise ValueError(f"{path}:{line_no}: pair_type must be counterfactual or paraphrase")
            seen.add(attempt_id)
            targets.append(item)
    if not targets:
        raise ValueError("target file contains no records")
    return targets


def validate_rc01_dataset(
    dataset_path: str | Path, targets_path: str | Path
) -> tuple[list[StudentAttempt], list[dict[str, Any]]]:
    """Validate casebook structure and exact target-to-attempt coverage."""
    attempts = load_attempts_jsonl(dataset_path)
    targets = load_targets(targets_path)
    validate_contrast_groups(attempts, expected_group_size=2)
    attempt_ids = {item.attempt_id for item in attempts}
    target_ids = {item["attempt_id"] for item in targets}
    if attempt_ids != target_ids:
        missing = sorted(attempt_ids - target_ids)
        extra = sorted(target_ids - attempt_ids)
        raise ValueError(f"target coverage mismatch; missing={missing}, extra={extra}")
    by_pair: dict[str, list[dict[str, Any]]] = {}
    for target in targets:
        by_pair.setdefault(target["pair_id"], []).append(target)
    declared_groups = {
        item.split_group_id for item in attempts if item.split_group_id is not None
    }
    if set(by_pair) != declared_groups:
        raise ValueError("target pair IDs must match casebook split_group_id values")
    for pair_id, members in by_pair.items():
        if len(members) != 2:
            raise ValueError(f"target pair {pair_id!r} must contain exactly two records")
        pair_types = {item["pair_type"] for item in members}
        if len(pair_types) != 1:
            raise ValueError(f"target pair {pair_id!r} must have one consistent pair_type")
        labels = [item["provisional_label"] for item in members]
        if pair_types == {"counterfactual"} and labels[0] == labels[1]:
            raise ValueError(f"counterfactual pair {pair_id!r} must specify distinct targets")
        if pair_types == {"paraphrase"} and labels[0] != labels[1]:
            raise ValueError(f"paraphrase pair {pair_id!r} must specify equivalent targets")
    return attempts, targets


def build_prompt(attempt: StudentAttempt) -> str:
    """Create a blind model prompt; reference targets and pair IDs are never included."""
    allowed_labels = "\n".join(
        f"- {label}: {description}"
        for label, description in sorted(PILOT_LABEL_DESCRIPTIONS.items())
    )
    return f"""You are evaluating the visible mathematical reasoning in one student response.
Do not infer a misconception from the final answer alone. If the work does not expose
enough reasoning to classify it, abstain.

Allowed diagnosis_label values:
{allowed_labels}

Return exactly one JSON object with these keys:
diagnosis_label (one allowed value or null),
evidence_spans (array of exact quotations from intermediate_work),
confidence (number from 0 to 1),
abstained (boolean),
reasoning_summary (short explanation),
instructional_response (brief student-facing next step).

If abstained is true, diagnosis_label must be null and evidence_spans must be empty.
If you assign a diagnosis, cite at least one exact span that supports it.
Do not invent steps or quote text that is not present.

TASK:
{attempt.prompt}

FINAL ANSWER:
{attempt.final_answer}

INTERMEDIATE WORK:
{attempt.intermediate_work}
"""


def parse_prediction(raw_content: str, attempt: StudentAttempt) -> tuple[Diagnosis, str]:
    """Parse and validate one model response against the submitted attempt."""
    try:
        payload = json.loads(raw_content)
    except json.JSONDecodeError as exc:
        raise ValueError(f"model output is not valid JSON: {exc.msg}") from exc
    required = {
        "diagnosis_label", "evidence_spans", "confidence", "abstained",
        "reasoning_summary", "instructional_response",
    }
    if not isinstance(payload, dict) or set(payload) != required:
        raise ValueError(f"model output must contain exactly {sorted(required)}")
    label = payload["diagnosis_label"]
    if label is not None and (
        not isinstance(label, str) or label not in PILOT_LABELS
    ):
        raise ValueError(f"unsupported diagnosis_label: {label!r}")
    confidence = payload["confidence"]
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        raise TypeError("confidence must be a number")
    if not math.isfinite(confidence) or not 0 <= confidence <= 1:
        raise ValueError("confidence must be finite and between 0 and 1")
    if not isinstance(payload["abstained"], bool):
        raise TypeError("abstained must be a boolean")
    spans = payload["evidence_spans"]
    if not isinstance(spans, list) or any(not isinstance(span, str) or not span for span in spans):
        raise ValueError("evidence_spans must be an array of non-empty strings")
    if payload["abstained"]:
        if label is not None or spans:
            raise ValueError("abstained outputs must have null label and no evidence spans")
    else:
        if label is None or not spans:
            raise ValueError("classified outputs require a label and at least one evidence span")
    if any(span not in attempt.intermediate_work for span in spans):
        raise ValueError("one or more evidence spans are not exact substrings of intermediate_work")
    for key in ("reasoning_summary", "instructional_response"):
        if not isinstance(payload[key], str) or not payload[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    diagnosis = Diagnosis(
        attempt_id=attempt.attempt_id,
        label=label,
        confidence=float(confidence),
        evidence_spans=tuple(spans),
        explanation=payload["reasoning_summary"],
        abstained=payload["abstained"],
    )
    return diagnosis, payload["instructional_response"]


def _label_for_score(diagnosis: Diagnosis) -> str:
    return ABSTAIN_LABEL if diagnosis.abstained else str(diagnosis.label)


def score_predictions(
    attempts: list[StudentAttempt],
    targets: list[dict[str, Any]],
    predictions: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Score provisional target agreement and strict paired success separately."""
    target_by_id = {item["attempt_id"]: item for item in targets}
    valid_ids = [item.attempt_id for item in attempts if item.attempt_id in predictions]
    expected = [
        ABSTAIN_LABEL if target_by_id[item_id]["expected_abstention"]
        else target_by_id[item_id]["provisional_label"]
        for item_id in valid_ids
    ]
    observed = [_label_for_score(predictions[item_id]["diagnosis"]) for item_id in valid_ids]
    correct = sum(a == b for a, b in zip(expected, observed, strict=True))
    labels = sorted(set(expected) | set(observed))
    confusion = {truth: {pred: 0 for pred in labels} for truth in labels}
    for truth, pred in zip(expected, observed, strict=True):
        confusion[truth][pred] += 1
    class_f1: list[float] = []
    for label in labels:
        tp = confusion[label][label]
        fp = sum(confusion[other][label] for other in labels if other != label)
        fn = sum(confusion[label][other] for other in labels if other != label)
        denom = 2 * tp + fp + fn
        class_f1.append(2 * tp / denom if denom else 0.0)

    pair_members: dict[str, list[dict[str, Any]]] = {}
    for target in targets:
        pair_members.setdefault(target["pair_id"], []).append(target)
    counterfactual_groups = [
        members for members in pair_members.values()
        if members[0]["pair_type"] == "counterfactual"
    ]
    paraphrase_groups = [
        members for members in pair_members.values()
        if members[0]["pair_type"] == "paraphrase"
    ]

    cf_evaluable = 0
    cf_changed = 0
    cf_exact = 0
    for members in counterfactual_groups:
        ids = [item["attempt_id"] for item in members]
        if not all(item_id in predictions for item_id in ids):
            continue
        cf_evaluable += 1
        predicted_labels = [_label_for_score(predictions[item_id]["diagnosis"]) for item_id in ids]
        target_labels = [
            ABSTAIN_LABEL if item["expected_abstention"] else item["provisional_label"]
            for item in members
        ]
        cf_changed += predicted_labels[0] != predicted_labels[1]
        cf_exact += predicted_labels == target_labels

    para_evaluable = 0
    para_invariant = 0
    para_exact = 0
    for members in paraphrase_groups:
        ids = [item["attempt_id"] for item in members]
        if not all(item_id in predictions for item_id in ids):
            continue
        para_evaluable += 1
        predicted_labels = [_label_for_score(predictions[item_id]["diagnosis"]) for item_id in ids]
        target_labels = [
            ABSTAIN_LABEL if item["expected_abstention"] else item["provisional_label"]
            for item in members
        ]
        para_invariant += (
            predicted_labels[0] == predicted_labels[1]
            and predicted_labels[0] != ABSTAIN_LABEL
        )
        para_exact += predicted_labels == target_labels

    abstention_cases = [
        item_id for item_id in valid_ids if target_by_id[item_id]["expected_abstention"]
    ]
    classifiable_cases = [
        item_id for item_id in valid_ids if not target_by_id[item_id]["expected_abstention"]
    ]
    appropriate_abstentions = sum(
        predictions[item_id]["diagnosis"].abstained for item_id in abstention_cases
    )
    inappropriate_abstentions = sum(
        predictions[item_id]["diagnosis"].abstained for item_id in classifiable_cases
    )
    return {
        "observations_expected": len(attempts),
        "observations_scored": len(valid_ids),
        "unparsed_or_failed": len(attempts) - len(valid_ids),
        "provisional_label_accuracy": correct / len(valid_ids) if valid_ids else None,
        "provisional_label_correct": correct,
        "provisional_label_denominator": len(valid_ids),
        "macro_f1_including_abstention": (
            sum(class_f1) / len(class_f1) if class_f1 else None
        ),
        "confusion_matrix": confusion,
        "counterfactual_pairs_expected": len(counterfactual_groups),
        "counterfactual_pairs_evaluable": cf_evaluable,
        "counterfactual_label_change_rate": (
            cf_changed / cf_evaluable if cf_evaluable else None
        ),
        "strict_counterfactual_pair_success": (
            cf_exact / cf_evaluable if cf_evaluable else None
        ),
        "strict_counterfactual_pair_success_count": cf_exact,
        "paraphrase_pairs_expected": len(paraphrase_groups),
        "paraphrase_pairs_evaluable": para_evaluable,
        "paraphrase_invariance": (
            para_invariant / para_evaluable if para_evaluable else None
        ),
        "strict_paraphrase_pair_success": (
            para_exact / para_evaluable if para_evaluable else None
        ),
        "appropriate_abstention": {
            "count": appropriate_abstentions,
            "denominator": len(abstention_cases),
            "rate": (
                appropriate_abstentions / len(abstention_cases)
                if abstention_cases else None
            ),
        },
        "inappropriate_abstention": {
            "count": inappropriate_abstentions,
            "denominator": len(classifiable_cases),
            "rate": (
                inappropriate_abstentions / len(classifiable_cases)
                if classifiable_cases else None
            ),
        },
        "paraphrase_note": "One paraphrase-equivalence pair is present; interpret its estimate descriptively only.",
        "reference_status": "single_researcher_provisional_targets_not_independent_ground_truth",
    }


def _ollama_chat(base_url: str, model: str, prompt: str) -> dict[str, Any]:
    url = base_url.rstrip("/") + "/api/chat"
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "format": "json",
        "options": {"temperature": 0, "seed": 42},
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.loads(response.read().decode("utf-8"))


def run_ollama(
    attempts: list[StudentAttempt],
    targets: list[dict[str, Any]],
    *,
    model: str,
    base_url: str,
    output_dir: str | Path,
) -> dict[str, Any]:
    """Run one deterministic Ollama request per attempt and preserve raw outputs."""
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    run_started_at = datetime.now(timezone.utc)
    run_started_monotonic = time.monotonic()
    predictions: dict[str, dict[str, Any]] = {}
    raw_records: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    for attempt in attempts:
        prompt = build_prompt(attempt)
        try:
            response = _ollama_chat(base_url, model, prompt)
            content = response["message"]["content"]
            diagnosis, instructional_response = parse_prediction(content, attempt)
            predictions[attempt.attempt_id] = {
                "diagnosis": diagnosis,
                "instructional_response": instructional_response,
            }
            raw_records.append({
                "attempt_id": attempt.attempt_id,
                "request_prompt": prompt,
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "raw_response": response,
                "parse_status": "valid",
            })
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, KeyError,
                TypeError, ValueError, json.JSONDecodeError) as exc:
            message = f"{type(exc).__name__}: {exc}"
            failures.append({"attempt_id": attempt.attempt_id, "error": message})
            raw_records.append({
                "attempt_id": attempt.attempt_id,
                "request_prompt": prompt,
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "raw_response": None,
                "parse_status": "failed",
                "error": message,
            })

    with (destination / "raw_outputs.jsonl").open("w", encoding="utf-8") as stream:
        for record in raw_records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    serial_predictions = []
    for attempt_id, item in predictions.items():
        diagnosis = item["diagnosis"]
        serial_predictions.append({
            "attempt_id": attempt_id,
            "diagnosis": {
                "label": diagnosis.label,
                "confidence": diagnosis.confidence,
                "evidence_spans": list(diagnosis.evidence_spans),
                "explanation": diagnosis.explanation,
                "abstained": diagnosis.abstained,
            },
            "instructional_response": item["instructional_response"],
        })
    with (destination / "predictions.jsonl").open("w", encoding="utf-8") as stream:
        for record in serial_predictions:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")

    metrics = score_predictions(attempts, targets, predictions)
    run_finished_at = datetime.now(timezone.utc)
    run_metadata = {
        "started_at": run_started_at.isoformat(),
        "finished_at": run_finished_at.isoformat(),
        "duration_seconds": round(time.monotonic() - run_started_monotonic, 6),
        "python_version": platform.python_version(),
        "radiant_version": RADIANT_VERSION,
        "code_commit": os.environ.get("RADIANT_CODE_COMMIT") or os.environ.get("GITHUB_SHA"),
        "prompt_template_version": PROMPT_TEMPLATE_VERSION,
        "ollama_version": os.environ.get("OLLAMA_VERSION"),
        "model_digest": os.environ.get("OLLAMA_MODEL_DIGEST"),
    }
    result = {
        "experiment_id": "RADIANT-RC01",
        "run_metadata": run_metadata,
        "experiment_id": "RADIANT-RC01",
        "model": model,
        "provider": "ollama",
        "base_url": base_url,
        "inference": {"temperature": 0, "seed": 42, "stream": False},
        "failures": failures,
        "metrics": metrics,
    }
    (destination / "metrics.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run or validate RADIANT-RC01.")
    parser.add_argument("--dataset", default="data/pilot_casebook_author_draft.jsonl")
    parser.add_argument("--targets", default="data/rc01_author_provisional_targets.jsonl")
    parser.add_argument("--output", default="results/rc01")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--model")
    parser.add_argument("--base-url", default="http://localhost:11434")
    args = parser.parse_args()
    attempts, targets = validate_rc01_dataset(args.dataset, args.targets)
    if args.validate_only:
        print(json.dumps({
            "status": "valid",
            "attempts": len(attempts),
            "pairs": len({item["pair_id"] for item in targets}),
            "counterfactual_pairs": sum(
                item["pair_type"] == "counterfactual" for item in targets
            ) // 2,
            "paraphrase_pairs": sum(
                item["pair_type"] == "paraphrase" for item in targets
            ) // 2,
            "target_provenance": "single-researcher provisional; not independent annotations",
        }, indent=2))
        return 0
    if not args.model:
        parser.error("--model is required unless --validate-only is used")
    result = run_ollama(
        attempts, targets, model=args.model, base_url=args.base_url, output_dir=args.output
    )
    print(json.dumps(result, indent=2))
    return 0 if not result["failures"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
