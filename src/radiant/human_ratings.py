"""Blinded human ratings for RADIANT outputs.

These records preserve rater-level ordinal judgments. They are not model
predictions, reference labels, or validated psychometric measurements.
"""
from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

DIAGNOSTIC_CRITERIA = frozenset(
    {
        "label_correctness",
        "evidence_support",
        "diagnostic_specificity",
        "epistemic_restraint",
    }
)
SOCRATIC_CRITERIA = frozenset(
    {
        "relevance_to_reasoning",
        "reasoning_elicitation",
        "adaptive_follow_through",
        "answer_disclosure_management",
        "clarity_accessibility",
    }
)
BEHAVIOUR_FLAGS = frozenset(
    {
        "productive_question",
        "generic_question",
        "premature_solution_disclosure",
        "appropriate_direct_explanation",
        "unsupported_feedback",
        "repetitive_prompt",
    }
)


def _validate_scores(
    scores: dict[str, int],
    expected: frozenset[str],
    field: str,
) -> None:
    if not isinstance(scores, dict) or set(scores) != expected:
        raise ValueError(f"{field} must contain exactly: {', '.join(sorted(expected))}")
    for name, score in scores.items():
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 4:
            raise ValueError(f"{field}.{name} must be an integer from 0 to 4")


@dataclass(frozen=True, slots=True)
class DiagnosticRatings:
    """Four independent 0–4 diagnostic-competence ratings."""

    label_correctness: int
    evidence_support: int
    diagnostic_specificity: int
    epistemic_restraint: int

    def __post_init__(self) -> None:
        _validate_scores(
            {
                "label_correctness": self.label_correctness,
                "evidence_support": self.evidence_support,
                "diagnostic_specificity": self.diagnostic_specificity,
                "epistemic_restraint": self.epistemic_restraint,
            },
            DIAGNOSTIC_CRITERIA,
            "diagnosis",
        )


@dataclass(frozen=True, slots=True)
class SocraticRatings:
    """Five independent 0–4 tutoring-behaviour ratings."""

    relevance_to_reasoning: int
    reasoning_elicitation: int
    adaptive_follow_through: int
    answer_disclosure_management: int
    clarity_accessibility: int

    def __post_init__(self) -> None:
        _validate_scores(
            {
                "relevance_to_reasoning": self.relevance_to_reasoning,
                "reasoning_elicitation": self.reasoning_elicitation,
                "adaptive_follow_through": self.adaptive_follow_through,
                "answer_disclosure_management": self.answer_disclosure_management,
                "clarity_accessibility": self.clarity_accessibility,
            },
            SOCRATIC_CRITERIA,
            "socratic",
        )


@dataclass(frozen=True, slots=True)
class HumanRating:
    """One annotator's immutable first-pass rating of one evaluated output."""

    evaluation_id: str
    annotator_id: str
    attempt_id: str
    rubric_version: str
    diagnosis: DiagnosticRatings | None = None
    socratic: SocraticRatings | None = None
    uncertainty_communication: int | None = None
    behaviour_flags: tuple[str, ...] = ()
    notes: str = ""

    def __post_init__(self) -> None:
        for name in ("evaluation_id", "annotator_id", "attempt_id", "rubric_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if (
            self.diagnosis is None
            and self.socratic is None
            and self.uncertainty_communication is None
        ):
            raise ValueError("at least one rating dimension must be supplied")
        if self.diagnosis is not None and not isinstance(
            self.diagnosis, DiagnosticRatings
        ):
            raise TypeError("diagnosis must be DiagnosticRatings or None")
        if self.socratic is not None and not isinstance(
            self.socratic, SocraticRatings
        ):
            raise TypeError("socratic must be SocraticRatings or None")
        if self.uncertainty_communication is not None and (
            isinstance(self.uncertainty_communication, bool)
            or not isinstance(self.uncertainty_communication, int)
            or not 0 <= self.uncertainty_communication <= 4
        ):
            raise ValueError("uncertainty_communication must be an integer from 0 to 4")
        if not isinstance(self.behaviour_flags, tuple) or any(
            not isinstance(flag, str) or flag not in BEHAVIOUR_FLAGS
            for flag in self.behaviour_flags
        ):
            raise ValueError("behaviour_flags contains an unknown flag")
        if len(self.behaviour_flags) != len(set(self.behaviour_flags)):
            raise ValueError("behaviour_flags must be unique")
        if self.behaviour_flags and self.socratic is None:
            raise ValueError("behaviour_flags require socratic ratings")
        if not isinstance(self.notes, str):
            raise TypeError("notes must be a string")


def _rating_from_record(record: dict[str, Any]) -> HumanRating:
    allowed = {
        "evaluation_id",
        "annotator_id",
        "attempt_id",
        "rubric_version",
        "diagnosis",
        "socratic",
        "uncertainty_communication",
        "behaviour_flags",
        "notes",
    }
    unknown = set(record) - allowed
    missing = {"evaluation_id", "annotator_id", "attempt_id", "rubric_version"} - set(record)
    if unknown:
        raise ValueError("unknown field(s): " + ", ".join(sorted(unknown)))
    if missing:
        raise ValueError("missing field(s): " + ", ".join(sorted(missing)))
    diagnosis = record.get("diagnosis")
    socratic = record.get("socratic")
    if diagnosis is not None:
        if not isinstance(diagnosis, dict):
            raise TypeError("diagnosis must be a JSON object or null")
        diagnosis = DiagnosticRatings(**diagnosis)
    if socratic is not None:
        if not isinstance(socratic, dict):
            raise TypeError("socratic must be a JSON object or null")
        socratic = SocraticRatings(**socratic)
    flags = record.get("behaviour_flags", [])
    if not isinstance(flags, list):
        raise TypeError("behaviour_flags must be a JSON array")
    return HumanRating(
        evaluation_id=record["evaluation_id"],
        annotator_id=record["annotator_id"],
        attempt_id=record["attempt_id"],
        rubric_version=record["rubric_version"],
        diagnosis=diagnosis,
        socratic=socratic,
        uncertainty_communication=record.get("uncertainty_communication"),
        behaviour_flags=tuple(flags),
        notes=record.get("notes", ""),
    )


def load_human_ratings_jsonl(path: str | Path) -> list[HumanRating]:
    """Load first-pass ratings, rejecting malformed and duplicate records."""
    source = Path(path)
    ratings: list[HumanRating] = []
    seen: set[tuple[str, str]] = set()
    with source.open("r", encoding="utf-8") as stream:
        for line_number, raw_line in enumerate(stream, start=1):
            if not raw_line.strip():
                continue
            try:
                record = json.loads(raw_line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{source}:{line_number}: invalid JSON: {exc.msg}") from exc
            if not isinstance(record, dict):
                raise TypeError(f"{source}:{line_number}: each record must be a JSON object")
            try:
                rating = _rating_from_record(record)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{source}:{line_number}: {exc}") from exc
            key = (rating.annotator_id, rating.evaluation_id)
            if key in seen:
                raise ValueError(
                    f"{source}:{line_number}: duplicate rating for annotator "
                    f"{key[0]!r}, evaluation {key[1]!r}"
                )
            seen.add(key)
            ratings.append(rating)
    return ratings


def write_human_ratings_jsonl(
    ratings: Iterable[HumanRating],
    path: str | Path,
) -> None:
    """Write ratings without collapsing rater identities or dimensions."""
    destination = Path(path)
    seen: set[tuple[str, str]] = set()
    with destination.open("w", encoding="utf-8", newline="\n") as stream:
        for rating in ratings:
            if not isinstance(rating, HumanRating):
                raise TypeError("all records must be HumanRating instances")
            key = (rating.annotator_id, rating.evaluation_id)
            if key in seen:
                raise ValueError(
                    f"duplicate rating for annotator {key[0]!r}, evaluation {key[1]!r}"
                )
            seen.add(key)
            stream.write(json.dumps(asdict(rating), ensure_ascii=False) + "\n")
