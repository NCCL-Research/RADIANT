"""Structural validation for controlled casebook contrast groups."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from radiant.schema import StudentAttempt


def validate_contrast_groups(
    attempts: Sequence[StudentAttempt],
    *,
    expected_group_size: int = 2,
) -> None:
    """Validate structural invariants for deliberately paired casebook records.

    For each non-null split_group_id, require the configured number of records,
    one shared task ID, identical prompt and final answer, and distinct
    intermediate work. This catches malformed pairs; it cannot establish that
    a manipulation changes only the intended cognitive or mathematical feature.
    """
    if isinstance(expected_group_size, bool) or not isinstance(expected_group_size, int):
        raise TypeError("expected_group_size must be an integer")
    if expected_group_size < 2:
        raise ValueError("expected_group_size must be at least 2")

    attempt_ids = [attempt.attempt_id for attempt in attempts]
    if len(attempt_ids) != len(set(attempt_ids)):
        raise ValueError("attempt IDs must be unique")

    groups: dict[str, list[StudentAttempt]] = defaultdict(list)
    for attempt in attempts:
        if attempt.split_group_id is not None:
            groups[attempt.split_group_id].append(attempt)

    for group_id, members in sorted(groups.items()):
        if len(members) != expected_group_size:
            raise ValueError(
                f"contrast group {group_id!r} must contain exactly "
                f"{expected_group_size} attempts; found {len(members)}"
            )
        task_ids = {item.task_id for item in members}
        if len(task_ids) != 1:
            raise ValueError(f"contrast group {group_id!r} must share one task_id")
        prompts = {item.prompt for item in members}
        if len(prompts) != 1:
            raise ValueError(f"contrast group {group_id!r} must have identical prompts")
        final_answers = {item.final_answer for item in members}
        if len(final_answers) != 1:
            raise ValueError(
                f"contrast group {group_id!r} must have identical final answers"
            )
        work = {item.intermediate_work for item in members}
        if len(work) != expected_group_size:
            raise ValueError(
                f"contrast group {group_id!r} must have distinct intermediate_work"
            )
