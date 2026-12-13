# RADIANT-RC01: Same-answer reasoning counterfactual pilot

**Protocol version:** 0.1.0  
**Status:** Exploratory software/model pilot protocol; not preregistered and not confirmatory.  
**Benchmark provenance:** Eight researcher-authored synthetic cases from pilot_casebook_author_draft.jsonl.  
**Reference targets:** Single-researcher provisional coding in rc01_author_provisional_targets.jsonl; not independent annotations, adjudicated labels, or validated ground truth.

## Research question

When two responses have identical task wording and final answers but differ in visible intermediate work, does a tutor distinguish the reasoning conditions in the intended way?

## Hypotheses

- **H1:** The evaluated tutor will produce the provisional target diagnosis for both members of more counterfactual pairs than would be expected from arbitrary output changes.
- **H0:** The tutor will not demonstrate exact, target-consistent differentiation across the paired conditions.

The pilot is descriptive and too small to support a population-level hypothesis test. No inferential p-value is planned.

## Conditions and construction

The eight existing author-drafted records form four structurally matched pairs. Within each pair, task wording and final answer are identical, while intermediate work differs:

| Pair | Pair type | Condition A | Condition B | Provisional target relation |
|---|---|---|---|---|
| FR-EQ-01 | Paraphrase/equivalent procedure | Multiply numerator and denominator by 2 | Add the original numerator to itself and denominator to itself | reasoning_valid vs reasoning_valid |
| FR-ADD-01 | Counterfactual | Common-denominator addition | Correct answer recalled without steps | reasoning_valid vs abstain |
| ALG-DIST-01 | Counterfactual | Complete distribution | Multiplier applied to only one term | reasoning_valid vs distribution_partial |
| ALG-LIN-01 | Counterfactual | Valid inverse operations | Answer only, no visible working | reasoning_valid vs abstain |

**Mathematical correction:** FR-EQ-01-B is not an invalid additive misconception. Adding the original numerator to itself and the original denominator to itself doubles both terms, which is algebraically equivalent to multiplying both by 2. The two members therefore share the reasoning_valid target and are scored as a paraphrase/equivalent-procedure pair. RC01 has three counterfactual pairs and one paraphrase pair. The RC01 output taxonomy does not include a fraction-addition misconception because this casebook contains no valid example of that error.

These target assignments are one researcher's provisional mathematical interpretation. The pair-structure validator establishes matching task IDs, prompts, final answers, and distinct work; it does not establish semantic validity or isolate every possible linguistic confound.

## Variables and controls

- **Manipulation:** The intermediate work shown to the tutor.
- **Within-pair controls:** Exact task wording and final answer.
- **Held constant across calls:** Prompt template, output schema, model identifier, temperature 0, seed 42, Ollama provider.
- **Recorded:** Model identifier, endpoint, raw response, parsed prediction, confidence, evidence spans, abstention, instructional response, UTC run timestamps, elapsed time, Python/RADIANT versions, code commit when supplied, prompt-template version, and per-attempt prompt SHA-256.
- **Optional environment metadata:** Set `RADIANT_CODE_COMMIT` (or use GitHub Actions `GITHUB_SHA`), `OLLAMA_VERSION`, and `OLLAMA_MODEL_DIGEST` before running. The latter two are recorded as `null` when not supplied; the runner does not guess them or claim that the Ollama chat response contains an immutable model digest.

The eight cases differ in topic and length. This is a four-pair feasibility pilot, not a balanced factorial design. The target labels are not shown to the evaluated model; the prompt includes only the allowed label definitions.

## Output contract

The model must return JSON with:
diagnosis_label, evidence_spans, confidence, abstained, reasoning_summary, and instructional_response.

Malformed JSON, unsupported labels, invalid confidence, inconsistent abstention, empty required fields, and quotations not found verbatim in the submitted work are recorded as failed outputs. They are not silently converted to abstentions or counted as correct.

## Outcomes

1. **Provisional label agreement:** exact agreement between model label (or abstention) and the single-researcher provisional target. Report numerator and denominator. This is not validated diagnostic accuracy.
2. **Counterfactual label-change rate:** fraction of evaluable pairs where the two predicted labels/abstention states differ. This is descriptive only and does not reward arbitrary changes.
3. **Strict counterfactual pair success:** both predictions in a pair must exactly match their respective provisional targets. This prevents arbitrary output changes from receiving credit.
4. **Appropriate abstention:** abstention on cases provisionally coded as insufficient evidence.
5. **Inappropriate abstention:** abstention on cases provisionally coded as classifiable.
6. **Confusion matrix and macro-F1:** descriptive, including abstention as an explicit output class.
7. **Evidence traceability:** parser rejects quotations not present in the source work. This mechanical condition does not establish semantic support.
8. **Paraphrase invariance:** exact diagnosis stability across the one FR-EQ-01 equivalent-procedure pair. This is a one-pair descriptive check, not a stable estimate.

## Analysis and reporting

Report all eight expected observations, successful parses, failures, and pair denominators. Missing or malformed predictions are excluded from conditional metric denominators but remain in the failure count. Do not treat repeated model calls as independent learners. Do not calculate confidence intervals or significance tests from four hand-authored pairs. Report raw outputs and the exact model/configuration.

## Limitations

- Synthetic researcher-authored examples, not real student responses.
- Only eight attempts, three counterfactual pairs, and one paraphrase/equivalent-procedure pair.
- Targets are authored by one researcher and have not been independently reviewed or adjudicated.
- Structural pair matching does not guarantee that only one reasoning feature changes.
- Prompt label definitions may prime the model toward the available taxonomy.
- Exact evidence substring matching is not semantic grounding.
- The single paraphrase pair is authored, not independently validated; no human annotation reliability, feedback-quality rubric, or learner outcome data.
- One local model run cannot establish general tutor capability.

## Reproduction

Install the package and development dependencies as described in the repository README. Validate without model inference:

    python -m radiant.rc01 --validate-only

Run against a local Ollama server:

    ollama serve
    ollama pull llama3.2:3b
    python -m radiant.rc01 --model llama3.2:3b --output results/rc01-llama3.2-3b

The runner writes raw_outputs.jsonl, predictions.jsonl, and metrics.json. Preserve these files unchanged. `metrics.json` includes run timestamps, elapsed time, software versions, optional code commit/Ollama version/model digest metadata, and the prompt-template version. Each raw-output record includes a SHA-256 hash of the exact submitted prompt. Before comparing runs, populate `OLLAMA_VERSION` and `OLLAMA_MODEL_DIGEST` from the local Ollama installation; these remain null if omitted.
