"""Example: heartbeat the model call, not just the fetch.

The fetch got a heartbeat in the retry example because fetches are
obviously slow. Model calls are slow too, often slower, and a draft over
a pile of sources can sit long enough that Temporal gives up on a worker
that was fine. draft_summary_in_chunks heartbeats between chunks of
sources, and this workflow sets heartbeat_timeout on the model step so
that signal is actually used.

    temporal server start-dev
    python -m patterns.worker   # plus this workflow registered
"""

from __future__ import annotations

from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from patterns.activities import draft_summary_in_chunks, gather_sources
    from patterns.models import ResearchRequest, ResearchResult
    from patterns.policies import TIMEOUTS, retry_policy


@workflow.defn
class ResearchWithModelHeartbeat:
    @workflow.run
    async def run(self, request: ResearchRequest) -> ResearchResult:
        sources = await workflow.execute_activity(
            gather_sources,
            request,
            start_to_close_timeout=TIMEOUTS["fetch"],
            retry_policy=retry_policy("fetch"),
        )
        return await workflow.execute_activity(
            draft_summary_in_chunks,
            args=[request.topic, sources],
            start_to_close_timeout=TIMEOUTS["model"],
            retry_policy=retry_policy("model"),
            heartbeat_timeout=timedelta(minutes=1),
        )
