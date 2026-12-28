"""Example: an approval gate on the saga, with a deadline.

PublishSaga publishes as soon as it is started. For anything a human is
meant to eyeball first, that is the wrong shape: the draft should exist
(so the reviewer can read the actual thing), and then the workflow
should wait. But not forever. A draft still waiting on Friday's
approval next month is not a control, it is clutter, and the saga
already knows how to clean up after itself.

So: create the draft, wait for the approve signal up to the deadline,
and let the outcome decide. Approved, publish and announce as usual.
Rejected or timed out, run the compensation for the one step that
landed (delete the draft) and hand back unpublished. No answer never
counts as yes, same rule as the research approval examples.

    temporal server start-dev
    python -m patterns.worker   # plus this workflow registered
"""

from __future__ import annotations

from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from patterns.activities import (
        announce,
        create_draft,
        delete_draft,
        publish,
        retract_publish,
    )
    from patterns.models import ResearchResult
    from patterns.policies import TIMEOUTS, retry_policy
    from patterns.saga import compensation_plan

# two days, same as the research deadline example: covers a weekend
# without letting a draft drift into next week
APPROVAL_DEADLINE = timedelta(days=2)

_COMPENSATIONS = {
    "delete_draft": delete_draft,
    "retract_publish": retract_publish,
}


@workflow.defn
class PublishSagaWithApproval:
    def __init__(self) -> None:
        self._approved: bool | None = None

    @workflow.signal
    def approve(self, decision: bool) -> None:
        self._approved = decision

    @workflow.query
    def approval_state(self) -> str:
        # same vocabulary as the research approval workflows, so one
        # polling client pattern works across all of them
        if self._approved is None:
            return "pending"
        return "approved" if self._approved else "rejected"

    @workflow.run
    async def run(self, result: ResearchResult) -> list[str]:
        done: list[str] = []
        completed: list[str] = []

        async def step(name, activity_fn):
            out = await workflow.execute_activity(
                activity_fn,
                result,
                start_to_close_timeout=TIMEOUTS["publish"],
                retry_policy=retry_policy("publish"),
            )
            completed.append(name)
            done.append(out)
            return out

        await step("create_draft", create_draft)

        try:
            await workflow.wait_condition(
                lambda: self._approved is not None,
                timeout=APPROVAL_DEADLINE,
            )
        except TimeoutError:
            self._approved = False

        if not self._approved:
            # take the draft back down rather than leaving it parked
            for undo_name in compensation_plan(completed):
                await workflow.execute_activity(
                    _COMPENSATIONS[undo_name],
                    result,
                    start_to_close_timeout=TIMEOUTS["publish"],
                    retry_policy=retry_policy("publish"),
                )
            done.append("not published (no approval)")
            return done

        try:
            await step("publish", publish)
            await step("announce", announce)
        except Exception:
            for undo_name in compensation_plan(completed):
                await workflow.execute_activity(
                    _COMPENSATIONS[undo_name],
                    result,
                    start_to_close_timeout=TIMEOUTS["publish"],
                    retry_policy=retry_policy("publish"),
                )
            raise
        return done
