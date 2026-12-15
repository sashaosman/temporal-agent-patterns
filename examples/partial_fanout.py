"""Example: run a partial fan-out and read what survived.

FanOutResearchPartial (patterns.workflows) runs each subtopic as a
child workflow, same as FanOutResearch, but a branch that fails after
its retries comes back as a BranchResult with the error on it instead
of failing the whole run. This is the client side: start the fan-out,
wait for the branches, print one line per branch so a human can see
what came back and what did not, then decide whether what is left is
enough to use.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/partial_fanout.py

Partial results are a judgement call, not a success state. The
example exits nonzero when any branch failed, even though the
workflow itself completed, so a script wrapping it cannot mistake a
half finished fan-out for a clean one.
"""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from temporalio.client import Client

from patterns.fanout import BranchResult, failed, succeeded
from patterns.worker import TASK_QUEUE
from patterns.workflows import FanOutResearchPartial

TOPICS = ["agent identity", "tool permissions", "audit trails"]


def report_lines(branches: list[BranchResult]) -> list[str]:
    lines = []
    for branch in branches:
        if branch.ok and branch.result is not None:
            lines.append(f"ok    {branch.topic}: {branch.result.summary}")
        else:
            lines.append(f"fail  {branch.topic}: {branch.error}")
    done = len(succeeded(branches))
    lines.append(f"{done} of {len(branches)} branches succeeded")
    return lines


async def main() -> int:
    client = await Client.connect(
        os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")
    )
    branches = await client.execute_workflow(
        FanOutResearchPartial.run,
        TOPICS,
        id="research-partial-example",
        task_queue=TASK_QUEUE,
    )
    for line in report_lines(branches):
        print(line)
    return 1 if failed(branches) else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
