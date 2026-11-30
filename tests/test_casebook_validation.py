import pytest

from radiant.casebook_validation import validate_contrast_groups
from radiant.schema import StudentAttempt


def make_attempt(
    attempt_id: str,
    work: str,
    *,
    group: str | None = "pair-1",
    prompt: str = "Solve 2x = 8.",
    answer: str = "x = 4",
    task_id: str = "algebra-1",
) -> StudentAttempt:
    return StudentAttempt(
        task_id=task_id,
        attempt_id=attempt_id,
        prompt=prompt,
        final_answer=answer,
        intermediate_work=work,
        split_group_id=group,
    )


def test_valid_contrast_group_passes() -> None:
    attempts = [
        make_attempt("a", "2x = 8; x = 4."),
        make_attempt("b", "I divide 8 by 2 and get x = 4."),
    ]
    validate_contrast_groups(attempts)


def test_unpaired_records_are_ignored_as_independent_cases() -> None:
    attempts = [make_attempt("a", "work", group=None)]
    validate_contrast_groups(attempts)


def test_group_requires_exact_number_of_attempts() -> None:
    with pytest.raises(ValueError, match="must contain exactly 2"):
        validate_contrast_groups([make_attempt("a", "work")])


def test_group_requires_same_task_id() -> None:
    attempts = [
        make_attempt("a", "first work"),
        make_attempt("b", "second work", task_id="different-task"),
    ]
    with pytest.raises(ValueError, match="share one task_id"):
        validate_contrast_groups(attempts)


def test_group_requires_identical_prompt() -> None:
    attempts = [
        make_attempt("a", "first work"),
        make_attempt("b", "second work", prompt="Solve 3x = 12."),
    ]
    with pytest.raises(ValueError, match="identical prompts"):
        validate_contrast_groups(attempts)


def test_group_requires_identical_final_answer() -> None:
    attempts = [
        make_attempt("a", "first work"),
        make_attempt("b", "second work", answer="x = 5"),
    ]
    with pytest.raises(ValueError, match="identical final answers"):
        validate_contrast_groups(attempts)


def test_group_requires_distinct_intermediate_work() -> None:
    attempts = [
        make_attempt("a", "same work"),
        make_attempt("b", "same work"),
    ]
    with pytest.raises(ValueError, match="distinct intermediate_work"):
        validate_contrast_groups(attempts)


def test_attempt_ids_must_be_unique() -> None:
    attempts = [
        make_attempt("a", "first work"),
        make_attempt("a", "second work"),
    ]
    with pytest.raises(ValueError, match="attempt IDs must be unique"):
        validate_contrast_groups(attempts)


def test_expected_group_size_must_be_at_least_two() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        validate_contrast_groups([], expected_group_size=1)


def test_expected_group_size_rejects_boolean() -> None:
    with pytest.raises(TypeError, match="must be an integer"):
        validate_contrast_groups([], expected_group_size=True)
