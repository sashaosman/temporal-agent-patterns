"""Example: run the publish saga end to end.

PublishSaga (patterns.workflows) does draft, publish, announce as three
separate steps and compensates in reverse if one of them gives up. This
is the client side of that: build a result, start the workflow, print
what each step returned.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/publish_saga.py

If you want to watch the compensation path instead of the happy one,
make one of the saga activities raise for good (announce is the usual
candidate) and rerun: the workflow fails, but the history shows the
publish being retracted and the draft deleted first, which is the
whole point of the pattern.
"""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from temporalio.client import Client

from patterns.models import ResearchResult
from patterns.worker import TASK_QUEUE
from patterns.workflows import PublishSaga


async def main() -> None:
    client = await Client.connect(
        os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")
    )
    result = ResearchResult(
        topic="agent governance",
        summary="a short summary worth publishing",
        citations=["source on agent governance"],
        approved=True,
    )
    done = await client.execute_workflow(
        PublishSaga.run,
        result,
        id="publish-saga-example",
        task_queue=TASK_QUEUE,
    )
    for step in done:
        print(step)


if __name__ == "__main__":
    asyncio.run(main())
