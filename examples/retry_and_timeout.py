"""Example: retry and timeout settings for a research workflow.

Run against a local server (temporal server start-dev) with the worker
from this repo. The point of the example is the settings, not the work:
each activity kind gets the retry behaviour its failure mode deserves.

    fetch    sources come from flaky places. retry fast, retry often.
    model    slow and not free. longer backoff, fewer attempts.
    publish  side effects you do not want twice. two attempts, tops,
             and the receiving side should treat it as idempotent.

The presets live in patterns.policies so every workflow in a codebase
agrees on them instead of each author inventing their own numbers.
"""

from __future__ import annotations

from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from patterns.activities import draft_summary, gather_sources_in_chunks, publish
    from patterns.models import ResearchRequest
    from patterns.policies import TIMEOUTS, retry_policy


@workflow.defn
class ResearchWithRetries:
    @workflow.run
    async def run(self, request: ResearchRequest) -> str:
        sources = await workflow.execute_activity(
            gather_sources_in_chunks,
            request,
            start_to_close_timeout=TIMEOUTS["fetch"],
            retry_policy=retry_policy("fetch"),
            # the fetch heartbeats after each chunk of sources; a missing
            # heartbeat is how temporal tells a slow fetch from a dead one
            heartbeat_timeout=timedelta(minutes=1),
        )
        result = await workflow.execute_activity(
            draft_summary,
            args=[request.topic, sources],
            start_to_close_timeout=TIMEOUTS["model"],
            retry_policy=retry_policy("model"),
        )
        return await workflow.execute_activity(
            publish,
            result,
            start_to_close_timeout=TIMEOUTS["publish"],
            retry_policy=retry_policy("publish"),
        )
