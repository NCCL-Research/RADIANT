# Benchmark v2: casebook and provisional label manual

**Dataset:** `data/benchmark_v2_synthetic_author_draft.jsonl`  
**Annotations:** `data/benchmark_v2_author_provisional_annotations.jsonl`  
**Status:** Synthetic author-drafted pilot; provisional labels only; not independently annotated or adjudicated.

## Purpose

Benchmark v2 expands the pilot with 12 researcher-authored attempts arranged in six matched pairs. Within each pair, the task prompt and final answer are held constant while the visible intermediate work differs. The examples are designed to test whether a system uses reasoning evidence rather than relying on the answer alone.

The paired construction is a design intention, not proof that every contrast isolates only one cognitive feature. Independent reviewers must assess mathematical validity, wording confounds, and pair validity before the cases are used as held-out evidence.

## Provisional label definitions

| Label | Operational definition | Exclusion/boundary |
|---|---|---|
| `reasoning_valid` | The visible mathematical steps are valid and support the stated answer or conclusion. | Do not infer this label from a correct final answer when the working is absent or contradictory. |
| `fraction_equivalence_additive_rule` | The work explicitly claims that adding the same fixed number to numerator and denominator preserves fraction equivalence as a general rule. | Adding the numerator to itself and denominator to itself doubles both terms and is equivalent to multiplying by 2; that is valid. |
| `distribution_partial` | In expanding a multiplier over a sum, the work applies the multiplier to only one term. | Do not use when the expression is not a product over a sum or the work is insufficient to infer the operation. |
| `equality_balance_violation` | The work explicitly applies an equation transformation to one side only while leaving the other side unchanged. | Do not infer this from an incorrect final answer without a visible one-sided operation. |
| `sign_error` | The work applies an incorrect sign to a term during an inverse-operation or rearrangement step. | Distinguish a sign error from an unrelated arithmetic error; quote the exact transformation. |
| `insufficient_evidence` | The final answer is present but the visible work does not reveal enough reasoning to assign a specific reasoning label. | This is an evidence-status outcome, not a misconception label. |

These definitions are provisional and require independent mathematical and educational review before a confirmatory study.

## Casebook inventory

| Pair | Attempt A | Attempt B | Intended contrast |
|---|---|---|---|
| FR-EQ-02 | Valid algebraic demonstration that no integer numerator over 4 equals 2/3 | Claims adding 1 to numerator and denominator preserves equivalence | Fraction-equivalence rule |
| ALG-DIST-02 | Correct distribution | Multiplier applied only to the first term | Partial distribution |
| ALG-BAL-02 | Subtracts 3 from both sides | Subtracts 3 from only the left side | Equality preservation |
| FR-ADD-02 | Shows common-denominator addition | Gives remembered answer without method | Sufficient vs insufficient evidence |
| ALG-SIGN-02 | Correct inverse operation | Uses the wrong sign and copies a conflicting answer | Sign reasoning |
| ALG-MULT-02 | Divides both sides by 4 | Divides only the right-hand side | Equality preservation |

## Annotation format and provenance

Each record in the provisional annotation JSONL includes:
- attempt ID;
- explicit author annotator ID;
- classifiable/insufficient-evidence status;
- provisional labels;
- exact evidence spans;
- concise rationale;
- reference provenance and protocol version.

Every evidence span is an exact substring of the corresponding intermediate work. This verifies traceability only; it does not independently establish that the span semantically supports the label.

All labels currently have the same provenance: one researcher-authored provisional annotation. They must not be described as independent reference answers, adjudicated labels, or validated ground truth. See [reference and adjudication protocol](REFERENCE_ANSWERS_AND_ADJUDICATION.md).

## Structural checks completed

The 12 records have been checked for:
- unique attempt IDs;
- six groups of exactly two attempts;
- shared task ID, prompt, and final answer within each pair;
- distinct intermediate work within each pair;
- one annotation for every attempt;
- evidence spans traceable to the corresponding intermediate work.

These are structural and string-traceability checks. They do not establish semantic pair validity, taxonomy validity, annotation reliability, or model performance.

## Recommended next review

Before using benchmark v2 as a held-out evaluation set:
1. Have at least two independent annotators label every case blind to the provisional labels and pair identities.
2. Have independent mathematics reviewers check every solution and contrast.
3. Report pre-adjudication agreement and disagreements.
4. Adjudicate using the frozen reference protocol while preserving first-pass labels.
5. Revise ambiguous cases and re-annotate any cases affected by taxonomy changes.
6. Freeze a benchmark version and separate development from held-out cases by source/pair group.
