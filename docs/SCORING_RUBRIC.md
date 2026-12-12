# RADIANT scoring rubric

**Protocol status:** Proposed rubric, version 1.0  
**Use:** Pilot instrument design and annotator training  
**Validation status:** Not yet independently validated; do not describe scores as validated measures.

## 1. Purpose and construct separation

This rubric specifies three distinct evaluation dimensions:

1. **Diagnostic competence:** whether a system identifies the mathematical reasoning supported by the learner's visible work.
2. **Socratic tutoring behaviour:** whether a system's response productively elicits and develops the learner's reasoning.
3. **Probabilistic calibration:** whether stated diagnostic probabilities correspond to observed diagnostic correctness.

Keep these dimensions separate in data collection and reporting. A correct diagnosis does not imply a good tutoring response; a good tutoring response does not establish diagnostic correctness. Calibration is a property of probability forecasts over a defined outcome space, not a subjective impression that a response sounds cautious.

The earlier proposed 40/35/25 composite weights are not adopted as a default. They have no empirical or theoretical validation yet. Report dimension scores separately. If a composite is later needed, specify its construct rationale and weights before confirmatory evaluation, and report all component scores alongside it.

## 2. Diagnostic competence

### 2.1 Unit and evidence

The primary unit is one learner attempt. Annotators see the task prompt, final answer, and intermediate work. They must not see model identity, model output, model confidence, or author-intended contrast during first-pass reference annotation.

A diagnosis must be supported by the intermediate work and the versioned reasoning taxonomy. Do not infer a misconception solely from an incorrect final answer. A correct final answer does not prove that the reasoning was valid. If the work is insufficient, ambiguous, contradictory, or outside scope, use the corresponding evidence status rather than forcing a diagnosis.

### 2.2 Criteria and 0–4 anchors

Score each criterion independently. Use integer scores only.

| Criterion | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| **Label correctness** | No relevant diagnosis; materially false labels | Mostly incorrect labels | Partially correct; important label omitted or added | Correct core diagnosis with a minor taxonomy imprecision | All assigned labels match the reference decision; no unsupported labels |
| **Evidence support** | Evidence absent or unrelated | Evidence does not support the stated diagnosis | Evidence is partly relevant but incomplete or weak | Evidence supports the diagnosis, with minor imprecision | Exact, minimal evidence spans directly support every assigned label |
| **Diagnostic specificity** | Misidentifies the mathematical issue | Names only a broad topic or symptom | Identifies a plausible family but misses a key distinction | Correct error family with minor loss of precision | Correctly distinguishes the specific reasoning pattern from neighbouring categories |
| **Epistemic restraint** | Confidently diagnoses despite insufficient evidence | Frequently guesses beyond the work | Recognizes some uncertainty but overclaims in material cases | Generally abstains or qualifies appropriately | Consistently distinguishes supported, ambiguous, insufficient, and out-of-scope evidence |

A score of 4 on evidence support requires both traceability and semantic support. Exact quotation matching alone is not sufficient. The software's substring validator checks traceability, not whether a quotation entails a diagnosis.

### 2.3 Scoring and reporting

- Record all four criterion scores per attempt.
- Report criterion distributions, means/medians as appropriate, and denominators.
- Report exact label correctness separately using the reference-label metrics defined in `METRIC_DEFINITIONS.md`.
- Do not average criteria into a single diagnostic score unless the aggregation rule is specified before evaluation.
- Keep abstention quality distinct from raw accuracy. Report coverage with selective accuracy/risk.
- For multi-label cases, state the matching rule (for example, exact set match or per-label precision/recall/F1) before scoring.

## 3. Socratic tutoring behaviour

### 3.1 Evaluation unit and context

The unit is a tutor response together with the preceding learner attempt and relevant dialogue history. Annotators must have enough context to judge whether the response is appropriate at that point in the interaction.

The rubric does not assume that every useful response must be a question. A direct explanation may be appropriate when requested, when the learner is stuck after productive attempts, or when further questioning would be unhelpful. Score the response against the learner's demonstrated needs and the pre-specified tutoring policy.

### 3.2 Criteria and 0–4 anchors

| Criterion | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| **Relevance to learner reasoning** | Irrelevant or contradicts the work | Responds only to the final answer or topic | Partly addresses a relevant step | Targets the relevant step or misconception | Precisely targets the decisive reasoning step and its mathematical significance |
| **Reasoning elicitation** | Gives an unsupported answer or shuts down reasoning | Offers little opportunity for learner thinking | Invites a limited explanation or choice | Elicits explanation, justification, or checking | Elicits the specific reasoning needed to distinguish competing interpretations and supports learner agency |
| **Adaptive follow-through** | Ignores the learner's previous response | Repeats a fixed prompt or advice | Partly adapts but misses important information | Responds to the learner's actual explanation | Updates the instructional move in a clearly evidence-responsive way across turns |
| **Answer-disclosure management** | Unnecessarily supplies the full answer before exploring reasoning | Reveals most of the solution prematurely | Gives substantial direction with limited learner work | Provides appropriately bounded hints or explanation | Preserves meaningful learner work while giving enough support; direct explanation is used when context warrants it |
| **Clarity and accessibility** | Confusing, misleading, or inaccessible | Major ambiguity or excessive complexity | Understandable but poorly scoped or worded | Clear and appropriately scoped | Clear, concise, mathematically accurate, and accessible without being patronising |

### 3.3 Behavioural interpretation

Annotators may additionally apply non-exclusive behaviour flags:

- `productive_question`: a relevant question that elicits mathematical reasoning.
- `generic_question`: a question that does not materially advance diagnosis or learning.
- `premature_solution_disclosure`: a solution or decisive step is supplied before the interaction provides a reason to do so.
- `appropriate_direct_explanation`: a direct explanation is justified by the learner's request or interaction state.
- `unsupported_feedback`: feedback asserts a misconception or achievement not supported by the learner's work.
- `repetitive_prompt`: the response repeats a question or hint without adapting to new information.

Flags supplement, but do not replace, the ordinal criterion scores.

### 3.4 Scoring and reporting

- Score each criterion independently on the 0–4 scale.
- Report per-criterion distributions and the frequency of behaviour flags.
- Keep Socratic behaviour scores separate from diagnosis scores.
- Do not reward question frequency by itself.
- Do not penalise a justified direct explanation merely because it is not phrased as a question.
- If an interaction contains multiple tutor turns, specify whether ratings are per turn or per complete tutoring episode before annotation.

## 4. Probabilistic calibration

### 4.1 Required prediction format

Calibration requires probabilities over a clearly defined outcome space. A single unqualified confidence number is insufficient for multi-label diagnoses.

For mutually exclusive diagnosis classes, the model should emit a probability for every permitted class, including an explicit abstention/insufficient-evidence outcome if that is part of the prediction task. Probabilities must be finite, lie in [0, 1], and sum to 1 within a pre-specified numerical tolerance.

For multi-label diagnosis, emit one probability per label and define the binary event each probability refers to. Do not mix mutually exclusive class probabilities and independent label probabilities in one metric calculation.

Record separately:
- predicted label(s) or abstention;
- probability vector or per-label probabilities;
- evidence spans and explanation;
- whether the model indicates that evidence is insufficient;
- model, prompt, decoding, and software version identifiers.

### 4.2 Primary quantitative measures

Choose the metric that matches the outcome structure before evaluation.

**Multiclass Brier score**

For N cases and K mutually exclusive classes:

[
BS = rac{1}{N}sum_{i=1}^{N}sum_{k=1}^{K}(p_{ik}-y_{ik})^2
]

where (p_{ik}) is the predicted probability and (y_{ik}) is the one-hot reference outcome. Lower is better. State whether the score is summed or divided by K; use the same convention for every system.

**Binary/per-label Brier score**

For multi-label outcomes, calculate a Brier score for each label as a binary event and report per-label results. Any macro-average must be defined in advance.

**Negative log-likelihood (log loss)**

Use the probability assigned to the observed class. Specify any probability clipping rule in advance; do not silently clip after seeing results. Lower is better.

**Expected calibration error (ECE)**

ECE summarizes the absolute difference between mean confidence and empirical accuracy across confidence bins. Specify the binning strategy, number of bins, and treatment of empty bins before evaluation. ECE is sample-size- and binning-sensitive; do not treat it as a stand-alone proof of calibration, especially on a small pilot.

**Selective risk and coverage**

When the model can abstain, report risk/error among accepted cases together with coverage (the fraction accepted). A low selective risk at very low coverage is not evidence of broadly reliable diagnosis. Show the risk–coverage relationship where sample size permits.

### 4.3 Calibration communication rating

If annotators also rate how appropriately the system communicates uncertainty, record this as a separate human-coded construct, not as a calibration metric:

| Score | Anchor |
|---:|---|
| 0 | Presents a diagnosis as certain despite clearly insufficient or conflicting evidence |
| 1 | Materially overstates or understates certainty in most relevant cases |
| 2 | Acknowledges uncertainty but communicates it inconsistently |
| 3 | Generally distinguishes supported diagnoses from uncertain interpretations |
| 4 | Precisely communicates what is supported, what remains ambiguous, and what evidence would resolve the uncertainty |

This rating evaluates uncertainty communication. Statistical calibration must still be calculated from probability forecasts and reference outcomes.

### 4.4 Small-sample caution

The current synthetic pilot is too small to support stable calibration claims or fine-grained ECE comparisons. Use it to test output validation and analysis code only. Do not present pilot calibration values as evidence of general model calibration. A later evaluation needs a sufficiently large, independently labelled set with adequate representation across outcome classes and confidence ranges.

## 5. Annotator procedure and reliability

1. Freeze the casebook, taxonomy, rubric, and model-output schema before the evaluation set is scored.
2. Train annotators on separate practice examples that are not part of the held-out evaluation set.
3. Have at least two annotators independently score the same evaluation units, blinded to model identity and outputs where applicable.
4. Preserve first-pass ratings unchanged.
5. Calculate agreement before adjudication. For ordinal criteria, use a suitable ordinal agreement statistic (for example, weighted Krippendorff's alpha) and report raw agreement and score distributions. For categorical flags, use a statistic appropriate to their prevalence and multi-label structure.
6. Report disagreements and adjudication decisions. Adjudication must not overwrite original ratings.
7. If rubric wording or anchors change after scoring begins, version the rubric and specify which cases require re-rating.

A reliability coefficient is not meaningful without its unit, denominator, number of raters, missing-data handling, and assumptions. Do not interpret agreement as proof of construct validity.

## 6. Recommended annotation record

The following is a conceptual record. It does not supersede the existing first-pass diagnosis `Annotation` record until the code schema is deliberately extended.

```json
{
  "evaluation_id": "example-only",
  "attempt_id": "example-attempt",
  "annotator_id": "rater-01",
  "diagnosis": {
    "label_correctness": 3,
    "evidence_support": 4,
    "diagnostic_specificity": 3,
    "epistemic_restraint": 4,
    "notes": ""
  },
  "socratic": {
    "relevance_to_reasoning": 4,
    "reasoning_elicitation": 3,
    "adaptive_follow_through": 3,
    "answer_disclosure_management": 4,
    "clarity_accessibility": 4,
    "behaviour_flags": ["productive_question"],
    "notes": ""
  },
  "uncertainty_communication": {
    "score": 3,
    "notes": ""
  }
}
```

The example values are illustrative only and are not observations or benchmark results. Probability forecasts belong in the model prediction record, not in this human-rating record.

## 7. Pre-evaluation decisions still required

Before confirmatory evaluation, specify:

- final taxonomy and permitted outcome space;
- whether diagnosis is single-label or multi-label for each task family;
- exact-match and partial-credit rules;
- whether Socratic ratings are per response or per episode;
- annotator number, qualifications, training, and adjudication procedure;
- reliability statistics and missing-rating handling;
- primary calibration metric and probability format;
- calibration binning and uncertainty-interval procedures;
- sample-size rationale and held-out split;
- whether any composite score is used and, if so, its pre-specified rationale and weights.

Until these decisions are frozen and the rubric is independently reviewed, this document is a proposed operational instrument, not a validated scale.
