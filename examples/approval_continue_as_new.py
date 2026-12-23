"""Example: an approval wait that uses continue-as-new.

ResearchWithApproval waits in one run for as long as the human takes.
That history grows with every timer and signal check around it, and a
wait measured in weeks should not be one ever-growing history. This
version waits one round, and if nobody has answered it continues as new
with the round count carried over, so each run stays short. After the
last round it gives up unpublished, same rule as the deadline example:
no answer is never a yes.
"""

from __future__ import annotations

from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from patterns.activities import draft_summary, gather_sources
    from patterns.models import ResearchRequest, ResearchResult
    from patterns.policies import TIMEOUTS, retry_policy

WAIT_ROUND = timedelta(days=1)
MAX_ROUNDS = 5


def rounds_left_after(rounds_left: int, approved) -> int:
    """Rounds remaining once a wait round ends. Pure helper so the
    continue-as-new bookkeeping can be tested without a server."""
    if approved is not None:
        return 0
    return max(rounds_left - 1, 0)


@workflow.defn
class ApprovalWaitContinueAsNew:
    def __init__(self) -> None:
        self._approved: bool | None = None

    @workflow.signal
    def approve(self, decision: bool) -> None:
        self._approved = decision

    @workflow.query
    def approval_state(self) -> str:
        # same query as ResearchWithApproval, so a client watching a
        # long wait does not have to care which version is running;
        # note it only sees the current run, a fresh run after
        # continue-as-new starts pending again until it finishes
        if self._approved is None:
            return "pending"
        return "approved" if self._approved else "rejected"

    @workflow.run
    async def run(self, request: ResearchRequest, rounds_left: int = MAX_ROUNDS) -> ResearchResult:
        sources = await workflow.execute_activity(
            gather_sources,
            request,
            start_to_close_timeout=TIMEOUTS["fetch"],
            retry_policy=retry_policy("fetch"),
        )
        result = await workflow.execute_activity(
            draft_summary,
            args=[request.topic, sources],
            start_to_close_timeout=TIMEOUTS["model"],
            retry_policy=retry_policy("model"),
        )
        try:
            await workflow.wait_condition(
                lambda: self._approved is not None, timeout=WAIT_ROUND
            )
        except TimeoutError:
            pass

        remaining = rounds_left_after(rounds_left, self._approved)
        if self._approved is None and remaining > 0:
            workflow.continue_as_new(args=[request, remaining])
        if self._approved is None:
            result.summary += " (approval never arrived, not published)"
            return result
        result.approved = bool(self._approved)
        return result
