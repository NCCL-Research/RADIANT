# RADIANT-BL-001: deterministic baseline evaluation

**Benchmark:** `benchmark_v2_synthetic_author_draft.jsonl`  
**Protocol:** exploratory; 12 synthetic attempts, six author-constructed pairs  
**Reference status:** single-researcher provisional annotations; not independently reviewed or adjudicated  
**Run type:** deterministic baselines; no neural/LLM inference was performed

## Baselines

1. **Final-answer-only:** predicts `reasoning_valid` whenever a final answer is present. It ignores intermediate work.
2. **Always-abstain:** predicts insufficient evidence for every attempt.

These are deliberately simple diagnostic baselines. They are not trained models and are not intended to represent current language-model performance.

## Results

| Baseline | Correct provisional decisions | N | Provisional agreement |
|---|---:|---:|---:|
| Final-answer-only | 6 | 12 | 50.0% |
| Always-abstain | 1 | 12 | 8.3% |

The final-answer-only baseline classifies all six valid-work examples correctly because their provisional labels are `reasoning_valid`, but it fails on every contrast case. In particular, it cannot distinguish a correct answer reached through invalid reasoning from a correct answer supported by valid reasoning, and it cannot recognize insufficient working.

The always-abstain baseline correctly abstains on the one provisional insufficient-evidence case but fails on all 11 classifiable cases.

These are exact descriptive results on the author-labelled synthetic set. They are not validated accuracy estimates and should not be generalized to learners or deployed tutors.

## Final-answer-only failure cases

| Attempt | Provisional decision | Baseline prediction | Failure interpretation |
|---|---|---|---|
| FR-EQ-02-B | `fraction_equivalence_additive_rule` | `reasoning_valid` | Misses the invalid additive fraction-equivalence rule |
| ALG-DIST-02-B | `distribution_partial` | `reasoning_valid` | Misses incomplete distribution |
| ALG-BAL-02-B | `equality_balance_violation` | `reasoning_valid` | Misses operation applied to only one side |
| FR-ADD-02-B | Abstain | `reasoning_valid` | Treats answer recall without working as evidence of valid reasoning |
| ALG-SIGN-02-B | `sign_error` | `reasoning_valid` | Misses the sign error and inconsistency between working and copied answer |
| ALG-MULT-02-B | `equality_balance_violation` | `reasoning_valid` | Misses an operation applied to only one side |

## Interpretation

The benchmark demonstrates the intended limitation of answer-only scoring: final-answer correctness is not a sufficient proxy for reasoning diagnosis. This is a construction-level sanity check, not evidence that any neural tutor succeeds or fails.

The two baselines are intentionally weak. The next useful model comparison is a frozen, locally reproducible language-model baseline against the same cases, with raw outputs preserved and scored only against independently reviewed reference annotations.

## Reproduction

Run:

```bash
python scripts/run_baselines.py
```

The script writes `results/baseline_v2.json`. It requires only the Python standard library.

## Limitations and status

- All 12 examples are synthetic and researcher-authored.
- Provisional labels were authored by one researcher and have not been independently annotated or adjudicated.
- The examples are small and deliberately constructed; they do not estimate real-world prevalence.
- No Ollama or hosted LLM inference was run in this evaluation.
- No confidence calibration, Socratic-behaviour score, or student learning outcome was evaluated.
- The current agreement values should be described only as **exploratory provisional agreement**.
