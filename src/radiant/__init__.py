"""RADIANT research framework public API."""

from radiant.annotations import (
    Annotation,
    load_annotations_jsonl,
    validate_annotation_source,
    write_annotations_jsonl,
)
from radiant.casebook_validation import validate_contrast_groups
from radiant.evaluation import (
    counterfactual_pair_response_rate,
    paraphrase_pair_invariance,
    validate_diagnosis_evidence,
)
from radiant.evidence_metrics import evidence_span_metrics
from radiant.human_ratings import (
    DiagnosticRatings,
    HumanRating,
    SocraticRatings,
    load_human_ratings_jsonl,
    write_human_ratings_jsonl,
)
from radiant.metrics import (
    accuracy,
    confusion_matrix,
    counterfactual_response_rate,
    coverage,
    macro_f1,
    multilabel_exact_match,
    multilabel_per_class_metrics,
    paraphrase_invariance,
    per_class_metrics,
    selective_accuracy,
)
from radiant.schema import (
    CounterfactualPair,
    Diagnosis,
    LabelEvidence,
    ParaphrasePair,
    ReferenceDiagnosis,
    StudentAttempt,
)
from radiant.split_validation import validate_split_assignments

__version__ = "0.1.0"

__all__ = [
    "Annotation",
    "CounterfactualPair",
    "Diagnosis",
    "DiagnosticRatings",
    "HumanRating",
    "LabelEvidence",
    "ParaphrasePair",
    "ReferenceDiagnosis",
    "SocraticRatings",
    "StudentAttempt",
    "accuracy",
    "confusion_matrix",
    "counterfactual_pair_response_rate",
    "counterfactual_response_rate",
    "coverage",
    "evidence_span_metrics",
    "load_annotations_jsonl",
    "load_human_ratings_jsonl",
    "macro_f1",
    "multilabel_exact_match",
    "multilabel_per_class_metrics",
    "paraphrase_invariance",
    "paraphrase_pair_invariance",
    "per_class_metrics",
    "selective_accuracy",
    "validate_annotation_source",
    "validate_contrast_groups",
    "validate_diagnosis_evidence",
    "validate_split_assignments",
    "write_annotations_jsonl",
    "write_human_ratings_jsonl",
]