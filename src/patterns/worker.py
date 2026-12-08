"""Worker entry point: python -m patterns.worker

Expects a Temporal server reachable at TEMPORAL_ADDRESS (default
localhost:7233). Start one locally with: temporal server start-dev
"""

from __future__ import annotations

import asyncio
import os

from temporalio.client import Client
from temporalio.worker import Worker

from .activities import (
    draft_summary,
    gather_sources,
    gather_sources_in_chunks,
    publish,
)
from .workflows import (
    FanOutResearch,
    FanOutResearchPartial,
    ResearchWithApproval,
    ScheduledDigest,
)

TASK_QUEUE = "agent-patterns"


async def main() -> None:
    client = await Client.connect(os.environ.get("TEMPORAL_ADDRESS", "localhost:7233"))
    worker = Worker(
        client,
        task_queue=TASK_QUEUE,
        workflows=[
            ResearchWithApproval,
            FanOutResearch,
            FanOutResearchPartial,
            ScheduledDigest,
        ],
        activities=[gather_sources, gather_sources_in_chunks, draft_summary, publish],
    )
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
