"""Example: an approval gate in front of the partial fan-out.

FanOutResearchPartial starts one child workflow per subtopic the
moment it is called, and every branch spends fetches and model calls
whether anyone wanted the run or not. For a fan-out a human is meant
to approve first, the branch list itself is the thing under review:
these topics, at this cost, yes or no.

So the gate goes in front, before anything fans out. The workflow
takes the topic list, waits for the approve signal up to the deadline,
and only then starts the partial fan-out as a child workflow.
Rejected, it returns an empty branch list. Timed out, same: nothing
was started, so unlike the saga gate there is nothing to compensate,
a no costs nothing here. And no answer never counts as yes, same rule
as every other gate in this repo.

    temporal server start-dev
    python -m patterns.worker   # plus this workflow registered
"""

from __future__ import annotations

from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from patterns.fanout import BranchResult
    from patterns.workflows import FanOutResearchPartial

# two days, same as the other approval examples: covers a weekend
# without letting a queued fan-out drift into next week
APPROVAL_DEADLINE = timedelta(days=2)


def should_fan_out(approved) -> bool:
    """Whether the gate lets the fan-out start. Pure helper so the
    wait logic can be tested without a server. Only an explicit yes
    opens the gate; a no and a never answered wait both stay shut."""
    return approved is True


@workflow.defn
class FanOutResearchWithApproval:
    def __init__(self) -> None:
        self._approved: bool | None = None

    @workflow.signal
    def approve(self, decision: bool) -> None:
        self._approved = decision

    @workflow.query
    def approval_state(self) -> str:
        # same query as ResearchWithApproval, so callers waiting on
        # the gate can ask instead of reading history
        if self._approved is None:
            return "pending"
        return "approved" if self._approved else "rejected"

    @workflow.run
    async def run(self, topics: list[str]) -> list[BranchResult]:
        try:
            await workflow.wait_condition(
                lambda: self._approved is not None,
                timeout=APPROVAL_DEADLINE,
            )
        except TimeoutError:
            pass

        if not should_fan_out(self._approved):
            # nothing started, so there is nothing to take back down;
            # an empty branch list is the honest result
            return []

        return await workflow.execute_child_workflow(
            FanOutResearchPartial.run,
            topics,
            id=f"{workflow.info().workflow_id}-fanout",
        )
