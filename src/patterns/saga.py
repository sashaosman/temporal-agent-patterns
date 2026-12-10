"""Saga compensation: undoing steps that already landed when a later
step fails for good.

Retries handle a step that might still succeed. A saga handles the
other case: publish went out, then the announce step fails past its
retries, and leaving the publish up with no announcement is worse than
taking it back down. Each forward step names the activity that undoes
it, and compensation runs those in reverse order, latest step first,
because later steps usually build on earlier ones.
"""

from __future__ import annotations

# forward step -> activity that undoes it. A step with no entry has
# nothing to undo (reading sources, say) and is skipped, not an error.
STEP_COMPENSATIONS = {
    "create_draft": "delete_draft",
    "publish": "retract_publish",
    "announce": "retract_announcement",
}


def compensation_plan(completed: list[str]) -> list[str]:
    """Compensation activities for the steps that completed, reversed.

    Only completed steps get compensated: compensating a step that
    never ran can delete something another run owns.
    """
    plan = []
    for step in reversed(completed):
        undo = STEP_COMPENSATIONS.get(step)
        if undo is not None:
            plan.append(undo)
    return plan
