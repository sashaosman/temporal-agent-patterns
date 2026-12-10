"""Workflows: durable orchestration for agent work.

Three patterns that come up in every agent platform:

1. ResearchWithApproval: long running agent work with a human gate in the
   middle. The workflow waits for a signal for as long as the human takes.
   Days, if needed. No thread is held, no poller is burned.

2. FanOutResearch: split a broad question into subtopics, run them in
   parallel, and merge. Child workflows keep each branch's history clean.

3. ScheduledDigest: a cron style workflow that re-runs itself on a cadence
   using continue-as-new, so history never grows without bound.
"""

from __future__ import annotations

import asyncio
from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from .activities import (
        announce,
        create_draft,
        delete_draft,
        draft_summary,
        gather_sources,
        publish,
        retract_announcement,
        retract_publish,
    )
    from .fanout import BranchResult, collect_branches
    from .models import ResearchRequest, ResearchResult
    from .policies import TIMEOUTS, retry_policy
    from .saga import compensation_plan

_COMPENSATIONS = {
    "delete_draft": delete_draft,
    "retract_publish": retract_publish,
    "retract_announcement": retract_announcement,
}


@workflow.defn
class ResearchWithApproval:
    def __init__(self) -> None:
        self._approved: bool | None = None

    @workflow.signal
    def approve(self, decision: bool) -> None:
        self._approved = decision

    @workflow.query
    def approval_state(self) -> str:
        # callers should not have to dig through history to learn whether
        # the human has answered yet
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

        # The human gate. The workflow is durable while it waits: the worker
        # can restart, deploy, or crash, and the wait survives all of it.
        await workflow.wait_condition(lambda: self._approved is not None)
        result.approved = bool(self._approved)
        if not result.approved:
            return result

        await workflow.execute_activity(
            publish,
            result,
            start_to_close_timeout=TIMEOUTS["publish"],
            retry_policy=retry_policy("publish"),
        )
        return result


@workflow.defn
class FanOutResearch:
    @workflow.run
    async def run(self, topics: list[str]) -> list[ResearchResult]:
        handles = [
            workflow.start_child_workflow(
                ResearchWithApproval.run,
                ResearchRequest(topic=topic),
                id=f"research-{topic}",
            )
            for topic in topics
        ]
        return list(await asyncio.gather(*handles))


@workflow.defn
class FanOutResearchPartial:
    """Fan-out for when partial results beat no results.

    Same shape as FanOutResearch, but a branch that fails (its child
    workflow errors out after retries) comes back as a BranchResult
    with the error on it instead of failing the whole run. The caller
    decides whether the surviving branches are enough to proceed.
    """

    @workflow.run
    async def run(self, topics: list[str]) -> list[BranchResult]:
        handles = [
            workflow.start_child_workflow(
                ResearchWithApproval.run,
                ResearchRequest(topic=topic),
                id=f"research-partial-{topic}",
            )
            for topic in topics
        ]
        outcomes = await asyncio.gather(*handles, return_exceptions=True)
        return collect_branches(topics, list(outcomes))


@workflow.defn
class PublishSaga:
    """Draft, publish, announce, with compensation if a step gives up.

    Each forward step is recorded as it lands. If a later step fails
    past its retries, the compensations for the completed steps run in
    reverse (see patterns.saga) and the failure is re-raised, so the
    caller sees a failed run whose side effects were taken back down
    rather than a half published result sitting there quietly.
    """

    @workflow.run
    async def run(self, result: ResearchResult) -> list[str]:
        steps = [
            ("create_draft", create_draft),
            ("publish", publish),
            ("announce", announce),
        ]
        completed: list[str] = []
        done: list[str] = []
        try:
            for name, activity_fn in steps:
                done.append(
                    await workflow.execute_activity(
                        activity_fn,
                        result,
                        start_to_close_timeout=TIMEOUTS["publish"],
                        retry_policy=retry_policy("publish"),
                    )
                )
                completed.append(name)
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


@workflow.defn
class ScheduledDigest:
    @workflow.run
    async def run(self, request: ResearchRequest, runs_left: int) -> None:
        sources = await workflow.execute_activity(
            gather_sources, request, start_to_close_timeout=timedelta(minutes=5)
        )
        result = await workflow.execute_activity(
            draft_summary,
            args=[request.topic, sources],
            start_to_close_timeout=timedelta(minutes=10),
        )
        await workflow.execute_activity(
            publish, result, start_to_close_timeout=timedelta(minutes=2)
        )
        if runs_left > 1:
            await workflow.sleep(timedelta(hours=24))
            workflow.continue_as_new(
                args=[request, runs_left - 1],
            )
