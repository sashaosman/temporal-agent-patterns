"""Example: drive the continue-as-new approval wait from the client.

approval_continue_as_new.py is the workflow: it waits one round at a
time and continues as new between rounds so a long wait never becomes
one long history. This is the half someone actually runs. It starts
the workflow, sends the approval, and prints what came back.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/approval_wait_client.py

Pass --no-approve to leave the wait unanswered: the workflow keeps
waiting round by round and gives up unpublished after the last one
(five rounds of a day each, so do not sit and watch that; the point
is the code path, not the wait). The result line keeps the two
outcomes apart: approved and published reads nothing like a wait
that ran out.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from temporalio.client import Client

from approval_continue_as_new import ApprovalWaitContinueAsNew
from patterns.models import ResearchRequest, ResearchResult
from patterns.worker import TASK_QUEUE


def result_line(result: ResearchResult) -> str:
    if result.approved:
        return f"approved: {result.topic}: {result.summary}"
    return f"not published: {result.topic}: {result.summary}"


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-approve", action="store_true")
    parser.add_argument("--topic", default="agent audit trails")
    args = parser.parse_args()

    client = await Client.connect(
        os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")
    )
    handle = await client.start_workflow(
        ApprovalWaitContinueAsNew.run,
        args=[ResearchRequest(topic=args.topic), 5],
        id="research-approval-wait-example",
        task_queue=TASK_QUEUE,
    )
    if not args.no_approve:
        await handle.signal(ApprovalWaitContinueAsNew.approve, True)
    result = await handle.result()
    print(result_line(result))
    return 0 if result.approved else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
