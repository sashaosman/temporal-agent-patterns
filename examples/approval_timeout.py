"""Example: a human approval gate that does not wait forever.

ResearchWithApproval waits as long as the human takes, which is the right
default for work that must not go out unreviewed. Some work is not like
that. A digest that needed approval by Friday is just stale on Monday, and
a workflow parked for a month is a workflow nobody remembers approving.

So give the wait a deadline. wait_condition takes a timeout and raises
TimeoutError when it passes with no signal, and the workflow gets to
decide what a missed deadline means. Here it means: do not publish, hand
the draft back marked as timed out, and let a person pick it up again if
it still matters. The one thing it never means is "no answer counts as
yes".

    temporal server start-dev
    python -m patterns.worker   # plus this workflow registered
"""

from __future__ import annotations

from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from patterns.activities import draft_summary, gather_sources
    from patterns.models import ResearchRequest, ResearchResult
    from patterns.policies import TIMEOUTS, retry_policy

# How long a draft waits for a human before it gives up. Two days covers a
# weekend without letting things drift into next week.
APPROVAL_DEADLINE = timedelta(days=2)


@workflow.defn
class ResearchWithApprovalDeadline:
    def __init__(self) -> None:
        self._approved: bool | None = None

    @workflow.signal
    def approve(self, decision: bool) -> None:
        self._approved = decision

    @workflow.query
    def approval_state(self) -> str:
        # same vocabulary as the other approval workflows, so the
        # polling clients work here too: a deadline wait is exactly
        # the one people want to check on without waiting it out
        if self._approved is None:
            return "pending"
        return "approved" if self._approved else "rejected"

    @workflow.run
    async def run(self, request: ResearchRequest) -> ResearchResult:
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
                lambda: self._approved is not None,
                timeout=APPROVAL_DEADLINE,
            )
        except TimeoutError:
            result.summary += " (approval timed out, not published)"
            return result

        result.approved = bool(self._approved)
        return result
