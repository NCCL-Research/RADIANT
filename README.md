# RADIANT

**RADIANT — Reasoning Analysis and Diagnostic Investigation for Advanced Neural-informed Tutoring**

A research software project (by our ML division, Noggin Labs) investigating whether AI tutoring systems diagnose mathematical reasoning from students' intermediate work, rather than relying only on final answers.

## Research question

When two learners give the same final answer using different reasoning, does an AI tutor diagnose them differently for the right reasons?

## NCCL ecosystem

RADIANT is related to two complementary NCCL projects:

- [Noggimigo](https://github.com/NCCL-Research/noggimigo) is the Socratic tutoring runtime that may be evaluated by RADIANT.
- [AlphaAlgebra](https://github.com/NCCL-Research/AlphaAlgebra) is a separate symbolic mathematics project that explores exact algebra solving and independently verified derivations. It may provide mathematical tasks or a verification capability in future tutoring experiments, but it is **not currently a RADIANT dependency or a source of reasoning-diagnosis labels**.
- **Noggin** is the learner-facing adaptive learning experience.

RADIANT must keep mathematical correctness, reasoning diagnosis, evidence use, and feedback quality as distinct evaluation dimensions. A correct symbolic result does not by itself demonstrate that a tutor understood the learner's reasoning. See [AlphaAlgebra's ecosystem integration plan](https://github.com/NCCL-Research/AlphaAlgebra/blob/main/docs/ECOSYSTEM_INTEGRATION.md).

## Research dimensions

The software is being structured to support separate evaluation of:

- Diagnosis accuracy against protocol-defined reference labels.
- Counterfactual diagnostic sensitivity to controlled changes in relevant evidence.
- Paraphrase invariance when the underlying reasoning is unchanged.
- Abstention, coverage, and selective accuracy.
- Evidence spans and explanations, kept distinct from label correctness.
- Feedback quality, evaluated separately from diagnosis accuracy.
- Socratic tutoring behaviour and probabilistic calibration, specified in the [scoring rubric](docs/SCORING_RUBRIC.md).

The final taxonomy, hypotheses, sampling plan, annotation rubric, and confirmatory analysis must be specified and justified in the research protocol before evaluation.

## Repository structure

```text
src/radiant/
  schema.py       Typed records for attempts, diagnoses, and paired conditions
  datasets.py     Strict JSONL loading and export for benchmark attempts
  casebook_validation.py
                  Structural checks for controlled casebook contrast groups
  annotations.py  Independent first-pass annotation records and JSONL I/O
  metrics.py      Dependency-free metrics, including confusion matrices
  evaluation.py   Pair-aware metrics operating on typed diagnosis records
  rc01.py         RC01 preflight, structured Ollama adapter, and paired scoring
data/
  pilot_casebook_author_draft.jsonl
  rc01_author_provisional_targets.jsonl
  benchmark_v2_synthetic_author_draft.jsonl
  benchmark_v2_author_provisional_annotations.jsonl
  benchmark_v2_blinded_annotation_packet.jsonl
  benchmark_v2_independent_annotation_template.jsonl
scripts/
  run_baselines.py
tests/
  test_package.py
  test_schema.py
  test_metrics.py
  test_evaluation.py
  test_datasets.py
  test_casebook_validation.py
  test_pilot_casebook.py
  test_rc01.py
docs/
  DATA_AND_LABEL_SCHEMA.md
  METRIC_DEFINITIONS.md
  ANNOTATION_PROTOCOL.md
  SCORING_RUBRIC.md
  BENCHMARK_V2.md
  IMPLEMENTATION_ROADMAP.md
  RC01_PROTOCOL.md
  RC01_REPORT.md
  REFERENCE_ANSWERS_AND_ADJUDICATION.md
  BASELINE_EVALUATION_BL001.md
  INDEPENDENT_ANNOTATION_PACKET_GUIDE.md
results/
  baseline_v2.json
```

## Setup

Requires Python 3.11 or newer.

```bash
python -m pip install -e ".[dev]"
python -m pytest
ruff check src tests
```

GitHub Actions runs the test and lint commands on pushes and pull requests.

## Current implementation status

The repository contains typed research records, baseline metrics, pair-aware evaluation helpers, and JSONL dataset I/O with structural validation.

The JSONL validator checks record shape, required fields, unknown fields, and duplicate attempt identifiers. The casebook contrast validator additionally checks that each declared pair has the expected group size, shared task ID, identical prompt and final answer, and distinct intermediate work. These checks establish structural consistency only; they do **not** establish that a contrast isolates the intended reasoning feature or that a reference label is scientifically correct.

The eight-record synthetic pilot casebook passes the structural pair checks and remains unannotated. A separate first-pass annotation schema preserves each annotator's records independently and validates label/evidence completeness and exact quotation traceability. These checks do not establish semantic support or adjudicate disagreements. The casebook is researcher-authored material, not student data, an independently validated benchmark, or evidence of model performance. See [pilot casebook](data/pilot_casebook_author_draft.jsonl), [annotation protocol](docs/ANNOTATION_PROTOCOL.md), [scoring rubric](docs/SCORING_RUBRIC.md), and [implementation roadmap](docs/IMPLEMENTATION_ROADMAP.md).

Benchmark v2 adds 12 synthetic attempts in six matched pairs, with a provisional label manual and exact evidence annotations. See [BENCHMARK_V2.md](docs/BENCHMARK_V2.md). Structural pair and evidence-span traceability checks passed; this does not establish semantic validity or independent reference status.\n\nThe scoring rubric defines proposed 0–4 anchored ratings for diagnostic competence and Socratic tutoring behaviour, alongside probability-based calibration metrics. It is a proposed instrument and has not yet been independently validated. The dimensions are reported separately; no arbitrary weighted composite is treated as established.

The RC01 runner is available as a local evaluation adapter. It validates the eight-record synthetic casebook and its separate provisional target file, creates blind prompts, calls a local Ollama chat endpoint, validates structured JSON outputs and exact evidence quotations, and writes raw outputs, predictions, and metrics. It reports provisional target agreement, strict counterfactual-pair success, paraphrase invariance, and abstention separately.

The eight-record RC01 pilot contains three counterfactual pairs and one equivalent-procedure/paraphrase pair. Its reference targets are single-researcher provisional codes, not independent annotations or validated ground truth. The model adapter has not yet been run against a live model; no diagnostic performance results are claimed.

Validate the pilot without inference:

```bash
python -m radiant.rc01 --validate-only
```

Run a local model after starting Ollama:

```bash
ollama serve
ollama pull llama3.2:3b
python -m radiant.rc01 --model llama3.2:3b --output results/rc01-llama3.2-3b
```

The local model's exact revision/digest and Ollama version should be recorded with the generated artifacts before comparing runs.


### Benchmark v2 and reference status

Benchmark v2 adds 12 synthetic attempts across six matched reasoning pairs. The accompanying annotations are explicitly single-researcher provisional labels with exact evidence spans; they are not independent reference answers or adjudicated ground truth. The reference and adjudication workflow is specified in [REFERENCE_ANSWERS_AND_ADJUDICATION.md](docs/REFERENCE_ANSWERS_AND_ADJUDICATION.md). Do not promote these labels to gold/reference status until the independent annotation and adjudication release gate is completed.


### Independent annotation packet prepared

A blinded 12-case packet and blank annotation template are now available for two independent reviewers. The packet excludes provisional labels, original attempt IDs, and pair identities. The [packet guide](docs/INDEPENDENT_ANNOTATION_PACKET_GUIDE.md) defines reviewer blinding, submission, evidence quoting, and freeze procedures. This is preparation only: no independent reviewer submissions have been received, and the provisional labels remain unverified.

### Deterministic baseline evaluation

Two transparent deterministic baselines have been evaluated on the 12 v2 synthetic attempts: a final-answer-only rule (6/12 provisional agreement; 50.0%) and an always-abstain rule (1/12; 8.3%). Per-case failures and confusion matrices are stored in [baseline_v2.json](results/baseline_v2.json), with interpretation and limitations in [BASELINE_EVALUATION_BL001.md](docs/BASELINE_EVALUATION_BL001.md). These are weak rule baselines, not trained language models. No neural/LLM inference was run for BL-001. The results are exploratory agreement with single-author provisional labels, not validated accuracy or evidence about real learners.

Reproduce the deterministic baselines with:

```bash
python scripts/run_baselines.py
```

## Research integrity and data protection

- Keep research questions, hypotheses, procedures, and analysis decisions explicit.
- Separate synthetic tests, oracle tests, and real model evaluations.
- Record dataset provenance, permissions, annotation decisions, exclusions, and deviations.
- Report denominators, uncertainty, negative findings, and limitations.
- Do not commit identifiable student data or consent records.
