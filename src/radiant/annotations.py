"""Independent human annotation records and source-text validation."""
from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

from radiant.schema import LabelEvidence, StudentAttempt

ANNOTATION_STATUSES = frozenset(
    {"classifiable", "insufficient_evidence", "ambiguous", "out_of_scope"}
)


def _require_text(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True)
class Annotation:
    """One annotator's first-pass decision for one attempt.

    Store one record per (annotator_id, attempt_id). Do not overwrite these
    records with adjudicated labels; preserve adjudication separately.
    """

    annotator_id: str
    attempt_id: str
    status: str
    labels: tuple[str, ...]
    label_evidence: tuple[LabelEvidence, ...]
    rationale: str
    notes: str = ""

    def __post_init__(self) -> None:
        _require_text(self.annotator_id, "annotator_id")
        _require_text(self.attempt_id, "attempt_id")
        if self.status not in ANNOTATION_STATUSES:
            raise ValueError(
                "status must be one of: " + ", ".join(sorted(ANNOTATION_STATUSES))
            )
        if not isinstance(self.labels, tuple) or any(
            not isinstance(label, str) or not label.strip() for label in self.labels
        ):
            raise ValueError("labels must be a tuple of non-empty strings")
        if len(self.labels) != len(set(self.labels)):
            raise ValueError("annotation labels must be unique")
        if not isinstance(self.label_evidence, tuple) or any(
            not isinstance(item, LabelEvidence) for item in self.label_evidence
        ):
            raise TypeError("label_evidence must be a tuple of LabelEvidence records")
        evidence_labels = [item.label for item in self.label_evidence]
        if len(evidence_labels) != len(set(evidence_labels)):
            raise ValueError("label evidence labels must be unique")
        if self.status == "classifiable":
            if not self.labels:
                raise ValueError("classifiable annotations require at least one label")
            if set(evidence_labels) != set(self.labels):
                raise ValueError(
                    "classifiable annotations require evidence for every label"
                )
        elif self.labels or self.label_evidence:
            raise ValueError(
                "non-classifiable annotations must not include diagnosis labels or evidence"
            )
        _require_text(self.rationale, "rationale")
        if not isinstance(self.notes, str):
            raise TypeError("notes must be a string")


def validate_annotation_source(
    annotation: Annotation,
    attempt: StudentAttempt,
) -> None:
    """Ensure an annotation targets the supplied attempt and quotes its work."""
    if not isinstance(annotation, Annotation):
        raise TypeError("annotation must be an Annotation")
    if not isinstance(attempt, StudentAttempt):
        raise TypeError("attempt must be a StudentAttempt")
    if annotation.attempt_id != attempt.attempt_id:
        raise ValueError("annotation attempt_id must match the supplied attempt")
    for item in annotation.label_evidence:
        if any(span not in attempt.intermediate_work for span in item.evidence_spans):
            raise ValueError(
                f"evidence for annotation label {item.label!r} "
                "must occur in intermediate_work"
            )


def load_annotations_jsonl(path: str | Path) -> list[Annotation]:
    """Load first-pass annotations, rejecting malformed and duplicate records."""
    source = Path(path)
    annotations: list[Annotation] = []
    seen: set[tuple[str, str]] = set()
    allowed = {
        "annotator_id",
        "attempt_id",
        "status",
        "labels",
        "label_evidence",
        "rationale",
        "notes",
    }
    required = allowed - {"notes"}

    with source.open("r", encoding="utf-8") as stream:
        for line_number, raw_line in enumerate(stream, start=1):
            if not raw_line.strip():
                continue
            try:
                record = json.loads(raw_line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"{source}:{line_number}: invalid JSON: {exc.msg}"
                ) from exc
            if not isinstance(record, dict):
                raise TypeError(f"{source}:{line_number}: each record must be a JSON object")
            unknown = set(record) - allowed
            missing = required - set(record)
            if unknown:
                raise ValueError(
                    f"{source}:{line_number}: unknown field(s): "
                    + ", ".join(sorted(unknown))
                )
            if missing:
                raise ValueError(
                    f"{source}:{line_number}: missing field(s): "
                    + ", ".join(sorted(missing))
                )
            if not isinstance(record["labels"], list):
                raise TypeError("labels must be a JSON array")
            if not isinstance(record["label_evidence"], list):
                raise TypeError("label_evidence must be a JSON array")
            evidence = []
            for item in record["label_evidence"]:
                if not isinstance(item, dict) or set(item) != {"label", "evidence_spans"}:
                    raise ValueError(
                        "each label_evidence item must contain label and evidence_spans"
                    )
                spans = item["evidence_spans"]
                if not isinstance(spans, list):
                    raise TypeError("label evidence_spans must be a JSON array")
                evidence.append(LabelEvidence(item["label"], tuple(spans)))
            record["labels"] = tuple(record["labels"])
            record["label_evidence"] = tuple(evidence)
            try:
                annotation = Annotation(**record)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{source}:{line_number}: {exc}") from exc
            key = (annotation.annotator_id, annotation.attempt_id)
            if key in seen:
                raise ValueError(
                    f"{source}:{line_number}: duplicate annotation for "
                    f"annotator {key[0]!r}, attempt {key[1]!r}"
                )
            seen.add(key)
            annotations.append(annotation)
    return annotations


def write_annotations_jsonl(
    annotations: Iterable[Annotation],
    path: str | Path,
) -> None:
    """Write first-pass annotations without collapsing annotator identities."""
    destination = Path(path)
    seen: set[tuple[str, str]] = set()
    with destination.open("w", encoding="utf-8", newline="\n") as stream:
        for annotation in annotations:
            if not isinstance(annotation, Annotation):
                raise TypeError("all records must be Annotation instances")
            key = (annotation.annotator_id, annotation.attempt_id)
            if key in seen:
                raise ValueError(
                    f"duplicate annotation for annotator {key[0]!r}, attempt {key[1]!r}"
                )
            seen.add(key)
            stream.write(json.dumps(asdict(annotation), ensure_ascii=False) + "\n")
