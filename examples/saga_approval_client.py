"""Example: drive the saga approval workflow from the client side.

saga_approval_deadline.py is the workflow: it drafts, waits up to
two days for an approve signal, then publishes or compensates the
draft away. This is the half someone actually runs. It starts that
workflow, sends the approval, and prints what came back.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/saga_approval_client.py

Pass --no-approve to leave the gate shut: the workflow returns
with a not published line once the wait gives up, rather than
publishing on silence. No answer never counts as yes.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from temporalio.client import Client

from patterns.models import ResearchResult
from patterns.worker import TASK_QUEUE
from saga_approval_deadline import PublishSagaWithApproval

RESULT = ResearchResult(
    topic="agent governance",
    summary="a short summary worth publishing",
    citations=["source on agent governance"],
    approved=True,
)


def result_lines(done: list[str]) -> list[str]:
    if any("not published" in step for step in done):
        return [*done, "gate stayed shut: draft was taken back down, nothing published"]
    return [*done, f"{len(done)} steps completed"]


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-approve", action="store_true")
    args = parser.parse_args()

    client = await Client.connect(
        os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")
    )
    handle = await client.start_workflow(
        PublishSagaWithApproval.run,
        RESULT,
        id="publish-saga-approval-example",
        task_queue=TASK_QUEUE,
    )
    if not args.no_approve:
        await handle.signal(PublishSagaWithApproval.approve, True)
    done = await handle.result()
    for line in result_lines(done):
        print(line)
    return 0 if not any("not published" in s for s in done) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
