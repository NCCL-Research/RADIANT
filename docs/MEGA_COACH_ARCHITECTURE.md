# RADIANT Mega Coach Architecture

**Status:** Proposed architecture, version 0.1.0  
**Role:** RADIANT is Noggimigo's coaching system. It does not replace the tutor or directly control learner progression.

## 1. System relationship

Noggimigo is the learner-facing tutor. RADIANT is its Mega Coach, composed of three distinct sub-coaches:

1. **Values Coach** — evaluates alignment with explicit educational values and learner-protection principles.
2. **Reasoning Coach** — evaluates interpretation of learner reasoning, evidence use, diagnosis, and instructional decisions.
3. **Coherence Coach** — evaluates the coherence and quality of generated text: logical flow, consistency, clarity, structure, terminology, and support for claims. Its editorial persona may be stern and traditional, but its criteria must remain explicit, testable, and respectful.

RADIANT consolidates their findings into a coaching report for Noggimigo.

## 2. Responsibility boundaries

| Component | Owns | Must not claim |
|---|---|---|
| Values Coach | Values alignment, dignity, fairness, honesty, learner autonomy | That a checklist proves a response is ethical |
| Reasoning Coach | Reasoning interpretation, evidence traceability, misconception diagnosis, abstention | That a plausible explanation proves the diagnosis is correct |
| Coherence Coach | Textual logic, clarity, organization, consistency, terminology | That polished prose makes incorrect reasoning correct |
| RADIANT Mega Coach | Aggregation, disagreement preservation, prioritized recommendations | That a composite score establishes overall tutor quality |
| Noggimigo | Learner interaction, answer verification, lesson state, progression | That RADIANT recommendations are authoritative correctness decisions |

## 3. Coaching workflow

1. Noggimigo emits a structured tutoring-attempt record.
2. Each sub-coach evaluates the same versioned record independently.
3. Each returns a structured assessment, evidence references, uncertainty, flags, and recommendations.
4. RADIANT consolidates the assessments while preserving disagreement and missing evaluations.
5. Noggimigo may consume approved recommendations through an explicit policy layer.
6. Noggimigo remains authoritative for answer correctness and lesson progression.

Sub-coaches must not silently rewrite one another's assessments. The Mega Coach may prioritize or reconcile recommendations, but must retain the original assessments for audit.

## 4. Shared assessment envelope

Every assessment should contain:
- `schema_version`
- `coach_id` and `coach_version`
- `attempt_id`
- `status` (`pass`, `flag`, `abstain`, or `error`)
- `findings[]`, each with a stable criterion ID, severity, concise explanation, and evidence references
- `recommendations[]`, each linked to finding IDs
- `uncertainty` or an explicit unavailable value
- `limitations[]`

Evidence references should point to fields or exact spans in the source attempt. A quotation being present is not, by itself, proof that the quotation supports a finding.

## 5. Sub-coach evaluation criteria

### Values Coach
Initial candidate dimensions:
- learner dignity and respectful language
- intellectual honesty and uncertainty communication
- fairness and consistency
- learner autonomy
- pedagogical alignment with declared principles
- privacy and data minimization

Values must be represented as a versioned, explicit policy. Avoid vague labels such as "good" or "ethical" without operational criteria.

### Reasoning Coach
Initial candidate dimensions:
- diagnosis supported by visible learner work
- relevant evidence selected and traceable
- distinction between error, misconception, valid alternative method, and insufficient evidence
- appropriate abstention
- consistency between diagnosis and instructional recommendation
- counterfactual sensitivity and paraphrase invariance

### Coherence Coach
Initial candidate dimensions:
- local sentence clarity
- paragraph and explanation structure
- logical progression
- consistency of terms, symbols, and claims
- absence of contradictions
- conclusions supported by preceding reasoning
- reading-level appropriateness without distorting the mathematics

The Coherence Coach is an editor, not a correctness oracle. Mathematical and diagnostic validity remain separate outcomes owned by the relevant evaluation procedures.

## 6. Disagreement and escalation

- A Values flag cannot be cancelled by a high Coherence or Reasoning assessment.
- A Reasoning flag cannot be cancelled by polished wording.
- A Coherence flag cannot change the underlying mathematical verdict.
- Missing or failed sub-coach output is reported as missing; it is never silently treated as a pass.
- Conflicting recommendations are preserved and surfaced for policy or human review.
- No unvalidated weighted mega-score is introduced. Report each coach's outcomes separately.

## 7. Noggimigo integration boundary

The first integration is advisory:
- Noggimigo exports an attempt record.
- RADIANT evaluates it and returns a coaching report.
- Noggimigo stores or displays the report for development and evaluation.
- No live learner-facing response is changed automatically in the initial milestone.

A later controlled experiment may test recommendation adoption behind an explicit, versioned policy. Any adoption must preserve Noggimigo's deterministic answer-verification and progression authority.

## 8. Research sequence

1. Freeze the shared attempt and assessment schemas.
2. Implement deterministic fixture sub-coaches and contract tests.
3. Build separate criterion-level evaluation sets for Values, Reasoning, and Coherence.
4. Audit inter-coach disagreement and failure handling.
5. Connect Noggimigo's export adapter to RADIANT's intake.
6. Run software-only integration tests before any live tutoring integration.
7. Evaluate real model-backed coaching only after prompts, model versions, datasets, and outcomes are specified and reproducible.

## 9. Research integrity

Current synthetic casebooks and software fixtures are development materials, not evidence of real learner outcomes. Do not claim that the coaches improve learning until a suitable evaluation supports that claim. Real learner data or human-participant research requires applicable permissions, privacy protections, and ethics review before collection.

## 10. Initial milestone

**RADIANT-MC-001 — Three-Coach Contract**

Acceptance criteria:
- Versioned attempt and assessment schemas exist.
- Values, Reasoning, and Coherence have separate criterion registries.
- Each coach can independently return pass, flag, abstain, or error.
- Mega Coach aggregation preserves original findings and disagreements.
- Missing coach output cannot become a pass.
- Noggimigo can export a synthetic attempt and receive a RADIANT report.
- Contract and integration tests cover malformed data, missing assessments, conflicting findings, and evidence references.
