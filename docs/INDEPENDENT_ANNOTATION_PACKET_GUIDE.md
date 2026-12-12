# Independent annotation packet instructions — benchmark v2

**Protocol:** RADIANT-REF-001 draft 0.1  
**Packet:** `data/benchmark_v2_blinded_annotation_packet.jsonl`  
**Blank template:** `data/benchmark_v2_independent_annotation_template.jsonl`

## Reviewer eligibility and independence

Use two reviewers who can evaluate the mathematics and apply the label definitions. Reviewers must annotate independently and must not discuss individual cases until both first-pass files are submitted and frozen. The original case author should not count as either independent reviewer for this authored dataset.

## Blinding

The packet intentionally contains only:
- anonymous case ID;
- task prompt;
- final answer;
- intermediate work.

It omits:
- author-provisional labels and rationales;
- original attempt IDs;
- matched-pair IDs and pair groupings;
- any model predictions.

Do not try to reconstruct pairings or contact the case author about intended labels. Do not search for the provisional target file. Annotate only the visible evidence and the frozen taxonomy in [BENCHMARK_V2.md](BENCHMARK_V2.md).

## Annotation procedure

1. Each reviewer receives their own copy of the blinded packet and blank template.
2. Replace `REPLACE_WITH_REVIEWER_ID` with a stable pseudonymous reviewer ID in every record.
3. For each case, set `annotation_status` to one of:
   - `classifiable`
   - `insufficient_evidence`
   - `ambiguous`
   - `out_of_scope`
4. Add zero or more labels from the provisional taxonomy in [BENCHMARK_V2.md](BENCHMARK_V2.md).
5. For each assigned label, quote the exact supporting substring in `evidence_spans`. If multiple labels are assigned, make the rationale clear about which span supports which label.
6. Write a concise rationale applying the operational definition. Do not rely on the final answer alone to infer a misconception.
7. Note plausible alternatives or uncertainty rather than forcing a label.
8. Do not inspect the provisional annotations or compare notes before submission.

## Important annotation distinctions

- A correct final answer does not prove valid reasoning.
- An incorrect final answer does not, by itself, identify a misconception.
- Use insufficient evidence when the work does not expose a diagnosable reasoning process.
- Do not infer intention, ability, persistence, or a stable student trait from a single written response.
- If the mathematical work reveals a pattern not covered by the taxonomy, use `ambiguous` or note the taxonomy gap; do not invent a new label without recording the proposed definition.

## Submission and freeze

Return the completed JSONL file without changing case IDs or record count. Preserve the submitted file unchanged. The coordinator should:
- check schema and exact evidence-span traceability;
- timestamp and freeze both submissions;
- calculate pre-adjudication agreement before discussion;
- preserve each reviewer file;
- create separate adjudication records under the protocol.

Do not merge two reviewer files into one consensus file before calculating agreement.

## Limitations

The packet is a synthetic, researcher-authored pilot of 12 cases. Independent annotations can improve reference quality but do not establish ecological validity, student-population representativeness, or predictive validity. The taxonomy itself may need revision after expert review; any change requires versioning and potentially re-annotation.
