# Synthetic casebook annotation protocol

**Status:** Draft for pilot annotation. This is not a preregistration, a validated taxonomy, or an independently adjudicated benchmark.

## Purpose

Create a small, researcher-authored synthetic casebook for testing whether a tutoring system diagnoses mathematical reasoning from intermediate work rather than inferring reasoning from a final answer. The pilot is limited to fractions and introductory algebra.

All records in the accompanying pilot JSONL file are invented examples. They are not student data and must not be represented as observations of real learners.

## Annotation unit and blinding

The unit is one attempt. Annotators receive the task prompt, final answer, and intermediate work. They must not see model predictions, model explanations, model confidence, or the author's intended contrast while making their first-pass annotations.

For a genuine independent-annotation exercise, at least two annotators must complete the same cases separately before discussing disagreements. One annotator may not be described as independent from another. The case author should not count their own proposed labels as independent confirmation.

## Provisional label set

These are candidate labels for the pilot, not a validated taxonomy. Apply a label only when the supplied work contains sufficient evidence.

| Label | Operational definition | Do not apply when |
|---|---|---|
| `reasoning_valid` | The visible mathematical steps are valid and support the stated result. | The work is absent, materially incomplete, or contains an unresolved invalid step. |
| `fraction_equivalence_additive_rule` | The work explicitly treats adding the same fixed addend to numerator and denominator (rather than applying the same multiplicative factor) as a general equivalence rule. | The work adds the original numerator to itself and the original denominator to itself; that doubles both terms and is equivalent to multiplying by 2. |
| `distribution_partial` | The work expands a product over a sum but applies the multiplier to only one term. | The expression is not being expanded or the evidence is insufficient to infer the operation. |
| `insufficient_evidence` | The submitted work does not reveal enough reasoning to distinguish a valid method from a misconception. This is an evidence-status outcome, not a misconception diagnosis. | The work contains enough explicit steps to support a more specific label. |

Do not force every attempt into a misconception category. Annotators may mark a case ambiguous or out of scope and explain why.

**Boundary example:** For 2/3, the transformation (2 + 2)/(3 + 3) = 4/6 is valid because it doubles both numerator and denominator. It must not be labelled as an additive-equivalence misconception. By contrast, adding the same fixed number to numerator and denominator (for example, changing 2/3 to 3/4 by adding 1 to both) does not generally preserve the fraction. Multiple labels should be used only when distinct, independently supported patterns are present; do not multiply labels for one underlying error.

## Evidence-span rules

1. Quote the shortest contiguous exact substring of `intermediate_work` that supports the label.
2. Preserve spelling, symbols, spacing, and punctuation exactly.
3. A span must be present in the supplied work; do not paraphrase it.
4. Record one evidence entry per label. If a label needs multiple non-contiguous pieces, record each span in that label's evidence list.
5. If no span supports a misconception, do not invent one. Use an insufficient-evidence status and explain the absence.
6. A traceable quotation is not automatically sufficient evidence. Annotators must separately judge whether the quoted material supports the operational definition.

## Required annotation fields

For each attempt, record:

- `attempt_id`
- `annotator_id` (pseudonymous study-specific code)
- `status`: `classifiable`, `insufficient_evidence`, `ambiguous`, or `out_of_scope`
- `labels`: zero or more provisional taxonomy labels
- `label_evidence`: exact evidence spans keyed to each label
- `rationale`: concise explanation tied to the operational definition
- Confidence is not collected in this pilot; add it only after ordinal anchors are specified in advance.
- `notes`: ambiguity or rule questions

For `insufficient_evidence`, `ambiguous`, and `out_of_scope`, leave misconception labels empty. Do not treat insufficient evidence as a student misconception.

First-pass annotations are stored as separate records keyed by (annotator_id, attempt_id) using the `Annotation` record and annotation JSONL helpers. Preserve each annotator's original record; do not overwrite it with a consensus or adjudicated label. The software checks label-to-evidence completeness for classifiable annotations and exact quotation traceability against the source attempt. It does not judge whether the quoted evidence semantically supports the label.

## Independent review and adjudication

1. Freeze the pilot casebook version before annotation.
2. Give annotators the task, work, and label manual, but hide pair IDs and the author's intended contrast during first-pass annotation.
3. Collect annotations independently; do not discuss cases during this phase.
4. Calculate raw agreement and a suitable chance-corrected statistic only after the number of annotators and label structure are known. Report per-label agreement and the confusion/disagreement pattern; do not rely on one coefficient alone.
5. Adjudicate disagreements using the written definitions. Record original annotations, the adjudicated decision, the reason, and any manual change.
6. If definitions change, re-annotate affected cases under the revised manual and preserve the previous version.
7. Keep case validity review separate from label agreement: reviewers must independently judge whether each constructed contrast changes only the intended reasoning feature.

## Pair validity and leakage

Cases sharing a `split_group_id` are related variants and must remain in the same data split. The pair identifier is intentionally not embedded in the learner-facing prompt. Before evaluation, reviewers should verify:

- the task wording and final answer are held constant where the pair claims they are;
- the work differs in the intended reasoning feature;
- the proposed reference decision follows from the visible work;
- no accidental cue gives away the intended label;
- variants do not cross development and held-out splits.

A pair authored by one person and reviewed by that same person is not independently validated.

## Model-evaluation firewall

Do not expose reference labels or reference evidence to the model. Freeze the model, prompt, decoding parameters, and output schema before held-out evaluation. Keep raw model outputs immutable. Score diagnosis correctness, evidence-span agreement, semantic evidence support, explanation quality, and tutoring action as distinct outcomes.

Exact span matching measures quotation agreement only. It does not establish semantic entailment, sufficiency, or correctness of the diagnosis.

## Pilot limitations and next gate

The initial casebook is intentionally small and illustrative. It is suitable for testing annotation procedures and data handling, not for making performance claims or generalising to learners. Before a held-out model study, the taxonomy needs a literature-grounded review, the examples need independent validity review, and the cases need independent annotation and adjudication.