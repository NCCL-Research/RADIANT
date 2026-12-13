import pytest

from radiant.human_ratings import (
    DiagnosticRatings,
    HumanRating,
    SocraticRatings,
    load_human_ratings_jsonl,
    write_human_ratings_jsonl,
)


def diagnostic() -> DiagnosticRatings:
    return DiagnosticRatings(4, 3, 4, 3)


def socratic() -> SocraticRatings:
    return SocraticRatings(4, 3, 3, 4, 4)


def test_rating_record_keeps_dimensions_separate() -> None:
    rating = HumanRating(
        "eval-1",
        "rater-a",
        "attempt-1",
        "1.0",
        diagnosis=diagnostic(),
        socratic=socratic(),
        uncertainty_communication=3,
        behaviour_flags=("productive_question",),
    )
    assert rating.diagnosis.evidence_support == 3
    assert rating.socratic.reasoning_elicitation == 3
    assert rating.uncertainty_communication == 3
    assert rating.rubric_version == "1.0"


@pytest.mark.parametrize("score", [-1, 5, 1.5, True])
def test_diagnostic_scores_must_be_integers_from_zero_to_four(score) -> None:
    with pytest.raises(ValueError):
        DiagnosticRatings(score, 3, 3, 3)


def test_socratic_scores_must_be_integers_from_zero_to_four() -> None:
    with pytest.raises(ValueError, match="integer from 0 to 4"):
        SocraticRatings(3, 3, 3, 3, 5)


def test_rating_requires_at_least_one_dimension() -> None:
    with pytest.raises(ValueError, match="at least one rating dimension"):
        HumanRating("eval-1", "rater-a", "attempt-1", "1.0")


def test_behaviour_flags_require_socratic_ratings() -> None:
    with pytest.raises(ValueError, match="require socratic ratings"):
        HumanRating(
            "eval-1",
            "rater-a",
            "attempt-1",
            "1.0",
            diagnosis=diagnostic(),
            behaviour_flags=("productive_question",),
        )


def test_unknown_behaviour_flag_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown flag"):
        HumanRating(
            "eval-1",
            "rater-a",
            "attempt-1",
            "1.0",
            socratic=socratic(),
            behaviour_flags=("made_up_flag",),
        )


def test_human_rating_jsonl_round_trip_preserves_raters_and_scores(tmp_path) -> None:
    path = tmp_path / "ratings.jsonl"
    expected = [
        HumanRating("eval-1", "rater-a", "attempt-1", "1.0", diagnosis=diagnostic()),
        HumanRating("eval-1", "rater-b", "attempt-1", "1.0", socratic=socratic()),
    ]
    write_human_ratings_jsonl(expected, path)
    assert load_human_ratings_jsonl(path) == expected


def test_human_rating_jsonl_rejects_duplicate_rater_evaluation(tmp_path) -> None:
    path = tmp_path / "ratings.jsonl"
    rating = HumanRating("eval-1", "rater-a", "attempt-1", "1.0", diagnosis=diagnostic())
    write_human_ratings_jsonl([rating], path)
    path.write_text(path.read_text(encoding="utf-8") + path.read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="duplicate rating"):
        load_human_ratings_jsonl(path)


def test_human_rating_jsonl_rejects_unknown_fields(tmp_path) -> None:
    path = tmp_path / "ratings.jsonl"
    path.write_text(
        '{"evaluation_id":"e1","annotator_id":"r1","attempt_id":"a1",'
        '"rubric_version":"1.0","diagnosis":null,"socratic":null,'
        '"hidden_model_identity":"model-x"}\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="unknown field"):
        load_human_ratings_jsonl(path)
