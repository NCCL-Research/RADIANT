# Human rating records

**Status:** Software representation of the proposed rubric in
[SCORING_RUBRIC.md](SCORING_RUBRIC.md). The rubric is not independently
validated, and these records do not make it a validated measurement scale.

## Purpose

`radiant.human_ratings` stores ordinal human judgments separately from
model predictions, reference labels, and exact quotation-traceability metrics.
Each criterion is an integer from 0 through 4. Diagnostic competence and
Socratic tutoring behaviour remain separate dimensions; do not average them
into a composite by default.

## Record structure

A JSONL record contains:

- `evaluation_id`: stable identifier for the evaluated model output or
  response episode;
- `annotator_id` and `attempt_id`: preserve rater identity and link
  the rating to the learner-attempt record;
- `rubric_version`: required version identifier for the anchors applied;
- `diagnosis`: optional object containing all four diagnostic criteria;
- `socratic`: optional object containing all five tutoring criteria;
- `uncertainty_communication`: optional 0–4 rating;
- `behaviour_flags`: optional flags from the proposed rubric; flags require
  Socratic ratings;
- `notes`: optional free-text context.

At least one rating dimension is required. Each rater may submit one record per
evaluation ID; different raters' records are retained separately. The loader
rejects duplicate `(annotator_id, evaluation_id)` pairs, unknown fields,
incomplete criterion objects, and scores outside the 0–4 integer range.

## Example

```json
{
  "evaluation_id": "eval-example-01",
  "annotator_id": "rater-01",
  "attempt_id": "attempt-example-01",
  "rubric_version": "1.0",
  "diagnosis": {
    "label_correctness": 3,
    "evidence_support": 4,
    "diagnostic_specificity": 3,
    "epistemic_restraint": 4
  },
  "socratic": {
    "relevance_to_reasoning": 4,
    "reasoning_elicitation": 3,
    "adaptive_follow_through": 3,
    "answer_disclosure_management": 4,
    "clarity_accessibility": 4
  },
  "uncertainty_communication": 3,
  "behaviour_flags": ["productive_question"],
  "notes": ""
}
```

This example is illustrative, not an observation. The schema validates record
shape and score ranges only. It cannot establish that a rater applied the
anchors correctly, that evidence semantically supports a diagnosis, or that
raters agree. Those require a frozen protocol, independent ratings, reliability
analysis, and adjudication. Preserve first-pass ratings unchanged; store any
adjudication separately.

## API

Use `HumanRating`, `DiagnosticRatings`, and `SocraticRatings` to construct
typed records. `write_human_ratings_jsonl` and `load_human_ratings_jsonl`
provide JSONL persistence. No aggregation or reliability statistic is
calculated by this module.
