# Data and label schema

This document defines the minimum structure expected by the software. It does
not define the research label taxonomy. The taxonomy, annotation rubric,
adjudication process, and evidence rules must be justified in the study
protocol before evaluation begins.

## Unit of analysis

The primary record is one attempt at one mathematical task. Keep the
task prompt, final answer, and intermediate work as separate fields. Do not
infer intermediate reasoning from the final answer.

## Required fields

| Field | Meaning |
|---|---|
| task_id | Stable identifier for the mathematical task |
| attempt_id | Unique identifier for this attempt |
| prompt | Exact task wording presented to the learner |
| final_answer | Submitted final answer |
| intermediate_work | Supplied working or explanation |
| reference_label | Protocol-defined reference diagnosis; may be absent until annotation |
| split_group_id | Shared source-case ID for related variants; records without one are treated as independent for split validation |
| reference_evidence_spans | Optional exact quotations from intermediate_work supporting an independently assigned reference label |

New multi-label reference annotations use `reference_diagnoses`, where each
entry contains a label and its own exact evidence spans. Use
`evidence_status` to distinguish unassessed records from sufficient,
ambiguous, insufficient, or out-of-scope evidence. An insufficient or
out-of-scope attempt must not be assigned a misconception label. Model outputs
must be stored separately from reference annotations.

## Pair and split integrity

Use the same `split_group_id` for an original case and every paraphrase or
counterfactual derived from it. Run `validate_split_assignments()` before
evaluation to reject groups spanning multiple splits.

For intentionally controlled casebook pairs, run
`validate_contrast_groups()`. It checks group size, shared task ID, identical
prompt and final answer, and distinct intermediate work. It does not determine
whether the manipulation changes only the intended reasoning feature. That
requires independent substantive review.

## Data protection

- Do not commit names, email addresses, school identifiers, or other direct
  identifiers.
- Do not commit identifiable learner work without the required permissions.
- Use study-specific IDs rather than names.
- Keep consent records and any re-identification key outside this repository.
- Document data source, permissions, transformations, exclusions, and retention
  decisions before using any non-synthetic learner data.

## Annotation quality

Before calculating model metrics, specify:

1. The diagnosis categories and operational definitions.
2. What evidence is sufficient for each category.
3. How ambiguous, mixed, and unclassifiable attempts are handled.
4. Whether annotators work independently and how disagreements are resolved.
5. How annotator agreement will be reported.

Evidence spans must be exact substrings of intermediate_work; they record
traceable support, not proof that the reference label is correct. Do not treat
a model-generated label as ground truth.
