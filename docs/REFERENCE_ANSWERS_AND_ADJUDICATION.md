# RADIANT reference answers and adjudication protocol

**Protocol ID:** RADIANT-REF-001  
**Version:** Draft 0.1  
**Status:** Proposed workflow; no independent annotation or adjudication has yet been completed.

## 1. Purpose

Establish reference decisions for benchmark attempts independently of the model being evaluated. A reference decision consists of an evidence-status decision, zero or more taxonomy labels, exact supporting work spans, and a concise rationale tied to an operational definition.

The current v2 annotations in `data/benchmark_v2_author_provisional_annotations.jsonl` are authored by one researcher. They are provisional targets for software and baseline testing only. They are not independent reference answers, adjudicated ground truth, or a validated benchmark.

## 2. Annotation unit and materials

The unit is one attempt. Each annotator receives:
- task prompt;
- final answer;
- intermediate work;
- versioned label manual and boundary examples.

For first-pass annotation, hide:
- model identity and model output;
- author-provisional labels and rationales;
- pair ID, split-group ID, and intended contrast;
- other annotators' decisions.

The case author must not serve as an independent second annotator for their own authored labels. For a benchmark authored by one researcher, recruit at least two other qualified annotators for independent first-pass coding. If that is not feasible, report the labels as single-author provisional annotations and do not claim independent reference status.

## 3. Required annotation fields

For each (annotator_id, attempt_id), record:
- `status`: `classifiable`, `insufficient_evidence`, `ambiguous`, or `out_of_scope`;
- `labels`: zero or more labels from the frozen taxonomy;
- `evidence_spans`: exact, contiguous quotations from intermediate work, linked to each label;
- `rationale`: concise explanation applying the label definition;
- `alternative_interpretation`: plausible competing reading, or empty;
- `notes`: uncertainty or protocol issue;
- `protocol_version` and annotation timestamp.

For `insufficient_evidence`, `ambiguous`, and `out_of_scope`, do not force a misconception label. A correct final answer with no working may be insufficient evidence; an incorrect final answer alone does not establish a particular misconception.

## 4. Independent first-pass procedure

1. Freeze the casebook, taxonomy, scoring rubric, and annotation instructions.
2. Prepare a separate training set that is not part of the evaluation benchmark.
3. Train annotators on the training set and resolve questions about definitions before evaluation annotation begins.
4. Assign blinded case IDs and randomize case order independently for each annotator.
5. Obtain at least two independent annotations per attempt without discussion.
6. Preserve each original annotation immutably. Never replace first-pass records with consensus labels.
7. Calculate pre-adjudication agreement and inspect disagreement patterns before adjudication.

For multi-label labels, report per-label agreement and a suitable multi-label agreement method. For categorical evidence status, report raw agreement and a chance-corrected statistic suited to the design. For ordinal rubric scores, use an ordinal agreement statistic. Always report the number of annotators, cases, missing ratings, label prevalence, and denominator. Do not infer reliability from adjudicated labels.

## 5. Adjudication rules

Adjudication begins only after independent first-pass annotations have been frozen.

**Rule A — Evidence before interpretation.** Each proposed label must be supported by an exact span in the supplied intermediate work. If no span supports it, remove the label or mark the attempt insufficient/ambiguous as appropriate.

**Rule B — Apply definitions literally.** Resolve disagreements by the inclusion, exclusion, and boundary criteria in the frozen taxonomy. Do not broaden a label merely to force agreement.

**Rule C — Final answer is not a reasoning trace.** Do not infer a specific misconception from a wrong answer, and do not infer valid reasoning from a correct answer alone.

**Rule D — Distinguish insufficient from incorrect.** Use `insufficient_evidence` when the work does not identify a reasoning process. Use a misconception label only when the work positively demonstrates the defined pattern.

**Rule E — Preserve multiple supported labels.** Assign multiple labels only when each represents a distinct, independently supported reasoning feature. Do not duplicate labels for one underlying error.

**Rule F — Pair claims require pair-level review.** Reviewers must assess whether paired cases actually preserve the claimed controls and manipulate the intended feature. Structural equality of prompt/final answer is not proof of semantic equivalence or causal isolation.

**Rule G — Unresolved disagreement remains visible.** If the evidence and manual do not resolve a disagreement, retain the case as ambiguous or unresolved. Do not use majority vote as a substitute for a defensible definition.

**Rule H — Adjudicator independence.** The adjudicator should not see model identity or model predictions. The adjudicator may inspect anonymized first-pass labels, rationales, and source work. Record the adjudicator's decision and rationale separately.

## 6. Adjudication record

Store one separate record per attempt containing:
- attempt ID and protocol version;
- all first-pass annotation IDs;
- disagreement category;
- adjudicated status and labels;
- exact evidence spans and rationale;
- adjudicator ID and date;
- whether the case was retained, revised, or excluded;
- any taxonomy change required.

Never overwrite source annotations. If the taxonomy changes, increment its version, document the change, and re-annotate affected cases under the new version. Keep old and new versions linked.

## 7. Reference answer format

A reference answer should contain:
1. evidence status;
2. label(s), if classifiable;
3. exact evidence span(s) for each label;
4. mathematical explanation;
5. plausible alternative interpretation and why it was rejected, if applicable;
6. confidence/uncertainty note from the annotator, without converting it into a probability unless the protocol defines that task.

The reference answer should not contain a model-generated explanation or copy model predictions.

## 8. Release gate

Do not call v2 labels independent reference answers until all of the following are complete:
- [ ] taxonomy and boundary cases reviewed by qualified independent reviewers;
- [ ] at least two independent, blinded first-pass annotations per case;
- [ ] pre-adjudication agreement and disagreement analysis reported;
- [ ] disagreements adjudicated or explicitly left unresolved;
- [ ] pair validity reviewed independently;
- [ ] source annotations and adjudication records versioned and preserved;
- [ ] held-out split and leakage checks completed.

Until this gate is met, use the terms **author-provisional annotation**, **provisional target**, and **exploratory baseline agreement**. Do not use **gold label**, **ground truth**, or **validated accuracy**.
