# RADIANT-RC01 Pilot Report

**Report version:** 0.1.0  
**Date:** 2026-12-04  
**Implementation commit tested:** 51f75b78a2bb4e5bbb3b0d1b5634ae3e41a0e720  
**Status:** Software-validated; live model evaluation not executed.

## Abstract

RADIANT-RC01 operationalizes a controlled pilot asking whether a tutoring model distinguishes student reasoning when task wording and final answers are held constant. The implementation loads an existing eight-record researcher-authored synthetic casebook, validates four matched pairs, constructs prompts without case-specific reference targets, parses structured model responses, checks exact evidence-span traceability, and computes provisional target agreement, counterfactual pair success, paraphrase invariance, and abstention metrics. GitHub Actions passed all 116 tests and Ruff checks. No live model was evaluated: the hosted execution environment had no Ollama service available, and the user's desktop-local endpoint was not accessible from this environment. Consequently, there are no empirical tutor-performance results and the hypotheses remain untested.

## Introduction

RADIANT studies whether tutoring systems attend to the reasoning visible in student work rather than relying on final-answer correctness. RC01 focuses on same-answer contrasts: paired records share task wording and final answer but differ in intermediate work.

The repository's existing pilot casebook is synthetic and author-drafted. It is not a sample of actual learners and cannot support claims about misconception prevalence or educational effectiveness.

## Research question and hypotheses

**Research question:** When task wording and final answer are identical but visible intermediate work differs, does a tutor produce the intended diagnosis or abstain when evidence is insufficient?

- **H1:** The tutor will match the provisional targets for both members of more counterfactual pairs than would be expected from arbitrary output changes.
- **H0:** The tutor will not demonstrate target-consistent differentiation across the counterfactual pairs.

The pilot is descriptive. With three counterfactual pairs and single-researcher provisional targets, no confirmatory statistical test or population-level confidence interval is justified.

## Methods

### Benchmark and provenance

- Eight researcher-authored synthetic attempts.
- Four structurally matched pairs.
- Three counterfactual pairs and one equivalent-procedure/paraphrase pair.
- No real student data.
- No independent review, independent annotation, or adjudication.

The target assignments are stored separately in `data/rc01_author_provisional_targets.jsonl`. The evaluated model prompt does not include the case-specific target or pair ID. The available label definitions are disclosed so the model can return a structured category.

### Mathematical correction

The original draft treated the second fraction-equivalence response as an additive misconception. On review, this was incorrect: adding the original numerator to itself and the original denominator to itself doubles both terms and is equivalent to multiplying both by two. Both responses are therefore provisionally labelled valid and treated as an equivalent-procedure/paraphrase pair, not as a counterfactual misconception pair.

### Model interface and controls

The runner uses the local Ollama chat API. It sets temperature to 0, seed to 42, and non-streaming JSON output. It records the model identifier, endpoint, inference settings, raw API responses, parsed predictions, failures, and metrics. The prompt includes the task, final answer, and intermediate work, but not reference targets.

### Metrics

- Provisional label agreement, with explicit numerator and denominator.
- Confusion matrix and macro-F1, including abstention as an output class.
- Counterfactual label-change rate, reported descriptively only.
- Strict counterfactual pair success, requiring both pair members to match their respective provisional targets.
- Paraphrase invariance and strict paraphrase-pair success.
- Appropriate and inappropriate abstention, each with a denominator.
- Failed or unparsed outputs retained in the failure count.

Exact quotation matching checks source-text traceability only; it does not establish semantic support.

## Results

### Software validation (observed)

GitHub Actions on commit `51f75b78a2bb4e5bbb3b0d1b5634ae3e41a0e720` reported:

- **116 tests passed**.
- **Ruff:** all checks passed.
- RC01 preflight test: eight attempts and four pair records loaded; three counterfactual pairs and one paraphrase pair validated.
- CLI test: `python -m radiant.rc01 --validate-only` executed successfully in CI.
- Mocked end-to-end test: exercised the runner's parsing and serialization path and verified raw-output, prediction, and metrics files.

The mocked test uses deterministic fixture responses. It is a software integration test and is not counted as model evaluation.

### Empirical model evaluation

**Not executed.**

- Models evaluated: 0.
- Student-response observations evaluated by a live model: 0 of 8.
- Live model outputs: none.
- Diagnostic accuracy, macro-F1, counterfactual sensitivity, paraphrase invariance, and abstention rates: not estimable.
- Raw empirical outputs and empirical metrics files: not generated.

A connection attempt from the hosted execution container to `127.0.0.1:11434` found no Ollama service. This does not establish that Ollama is unavailable on the researcher's own computer; the hosted environment cannot access that desktop-local service.

## Error analysis and implementation revisions

1. The first CI run found a faulty prompt-leakage test: it incorrectly prohibited the model from seeing the allowed label vocabulary. The test was corrected to check that case-specific target and pair metadata are hidden.
2. Mathematical review found that the fraction-equivalence pair was incorrectly coded as a misconception contrast. It was reclassified as an equivalent-procedure pair and the target taxonomy for this pilot was narrowed accordingly.
3. Ruff identified type-validation exception choices and a test import style issue. These were corrected.
4. The final tested commit passed the complete suite and lint check.

These are observed implementation and benchmark-audit findings, not evidence about tutor performance.

## Discussion

RC01 now provides an executable local evaluation path and a stricter separation between software correctness and empirical evidence. The mathematical review also demonstrates why pair structure alone is insufficient: identical prompts and answers plus different wording do not guarantee different reasoning, and an apparent misconception may in fact be an equivalent valid procedure.

The benchmark remains too small and its labels too provisional to support validated diagnostic-accuracy claims. The single paraphrase pair gives only a feasibility check. A live model run is required before any statement can be made about whether a tutor attends to student reasoning.

## Limitations

- Eight synthetic, researcher-authored attempts only.
- Three counterfactual pairs and one paraphrase/equivalent-procedure pair.
- Single-researcher provisional targets; no independent annotators or adjudication.
- Pair structure does not prove that only one semantic variable differs.
- The prompt discloses the candidate label definitions, which may prime model responses.
- Exact quotations do not establish semantic grounding.
- No paraphrase set of adequate size, feedback-quality evaluation, human learner data, or educational outcome measure.
- No live model was run; the central research hypothesis remains untested.

## Conclusion

RADIANT-RC01 has advanced from an unexecuted design into a software-validated, reproducible pilot runner with an explicit protocol, provisional targets, structured model interface, metrics, tests, and report. It has **not** yet produced empirical evidence about an LLM tutor. The correct scientific conclusion is therefore **inconclusive: model hypothesis not tested**.

## Reproduction

From the repository root, with Python 3.11+ and development dependencies installed:

```bash
python -m pip install -e ".[dev]"
python -m pytest
ruff check src tests
python -m radiant.rc01 --validate-only
```

To run a local Ollama model:

```bash
ollama serve
ollama pull llama3.2:3b
python -m radiant.rc01 --model llama3.2:3b --output results/rc01-llama3.2-3b
```

The run writes `raw_outputs.jsonl`, `predictions.jsonl`, and `metrics.json` to the selected output directory. Record the exact model digest and Ollama version with the run before comparing models. Do not overwrite raw outputs.

## References

No external literature claims are made in this pilot report. The report describes repository artifacts and the RC01 software-validation run only.
