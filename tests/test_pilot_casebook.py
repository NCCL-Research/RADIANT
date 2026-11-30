from pathlib import Path

import radiant.casebook_validation
import radiant.datasets


CASEBOOK = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "pilot_casebook_author_draft.jsonl"
)


def test_author_draft_casebook_has_eight_attempts_in_four_valid_pairs() -> None:
    attempts = radiant.datasets.load_attempts_jsonl(CASEBOOK)
    assert len(attempts) == 8
    radiant.casebook_validation.validate_contrast_groups(attempts)
    assert {item.split_group_id for item in attempts} == {
        "FR-EQ-01",
        "FR-ADD-01",
        "ALG-DIST-01",
        "ALG-LIN-01",
    }


def test_author_draft_casebook_is_explicitly_unannotated() -> None:
    attempts = radiant.datasets.load_attempts_jsonl(CASEBOOK)
    assert all(not item.reference_labels for item in attempts)
    assert all(item.evidence_status == "unassessed" for item in attempts)
