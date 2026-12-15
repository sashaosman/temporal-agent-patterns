"""Example: an approval gate in front of the plain fan-out.

fanout_approval_gate.py gates FanOutResearchPartial, the fan-out
that tolerates a failing branch. The plain FanOutResearch is the
stricter sibling: every branch has to land, so a run that should not
have started costs more, and the case for asking first is stronger,
not weaker.

Same shape as the partial gate, for the same reasons. The workflow
takes the topic list, waits for the approve signal up to the
deadline, and only then starts FanOutResearch as a child workflow.
A no, or no answer inside two days, returns an empty result list
and starts nothing, so there is nothing to compensate. One wrinkle
worth knowing: each branch of FanOutResearch is itself a
ResearchWithApproval, with its own human gate inside. This gate
decides whether the run happens at all; the branch gates still
decide whether each draft gets published.

    temporal server start-dev
    python -m patterns.worker   # plus this workflow registered
"""

from __future__ import annotations

from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from patterns.models import ResearchResult
    from patterns.workflows import FanOutResearch

# two days, same as the other approval examples
APPROVAL_DEADLINE = timedelta(days=2)


def should_fan_out(approved) -> bool:
    """Whether the gate lets the fan-out start. Pure helper so the
    wait logic can be tested without a server. Only an explicit yes
    opens the gate; a no and a never answered wait both stay shut."""
    return approved is True


@workflow.defn
class FanOutPlainWithApproval:
    def __init__(self) -> None:
        self._approved: bool | None = None

    @workflow.signal
    def approve(self, decision: bool) -> None:
        self._approved = decision

    @workflow.query
    def approval_state(self) -> str:
        # same query as the other gates, so a caller waiting on any
        # of them polls the same way
        if self._approved is None:
            return "pending"
        return "approved" if self._approved else "rejected"

    @workflow.run
    async def run(self, topics: list[str]) -> list[ResearchResult]:
        try:
            await workflow.wait_condition(
                lambda: self._approved is not None,
                timeout=APPROVAL_DEADLINE,
            )
        except TimeoutError:
            pass

        if not should_fan_out(self._approved):
            return []

        return await workflow.execute_child_workflow(
            FanOutResearch.run,
            topics,
            id=f"{workflow.info().workflow_id}-fanout",
        )
