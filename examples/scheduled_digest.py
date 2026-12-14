"""Example: start a ScheduledDigest run.

ScheduledDigest (patterns.workflows) is the cron shaped one: gather,
draft, publish, sleep a day, then continue as new and do it again, so
the history stays flat no matter how long the digest runs. This is
the client side: pick a topic, say how many runs you want, start it.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/scheduled_digest.py

The workflow id is stable on purpose. Starting the example twice
with the server still holding the first run gets you a conflict
rather than two digests quietly publishing the same topic, which is
what you want from a schedule.
"""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from temporalio.client import Client

from patterns.models import ResearchRequest
from patterns.worker import TASK_QUEUE
from patterns.workflows import ScheduledDigest


def digest_workflow_id(topic: str) -> str:
    # one digest per topic; spaces and case should not mint a second one
    slug = "-".join(topic.lower().split())
    return f"scheduled-digest-{slug}"


async def main() -> None:
    client = await Client.connect(
        os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")
    )
    request = ResearchRequest(topic="agent governance")
    handle = await client.start_workflow(
        ScheduledDigest.run,
        args=[request, 3],
        id=digest_workflow_id(request.topic),
        task_queue=TASK_QUEUE,
    )
    print(f"started {handle.id}, first run {handle.first_execution_run_id}")


if __name__ == "__main__":
    asyncio.run(main())
