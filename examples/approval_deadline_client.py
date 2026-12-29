"""Example: drive the approval deadline workflow from the client.

approval_timeout.py is the workflow: it drafts, waits up to two
days for an approve signal, and hands the draft back unpublished
when the deadline passes. This is the half someone actually runs.
It starts that workflow, sends the approval, and prints what came
back.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/approval_deadline_client.py

Pass --no-approve to leave the gate unanswered: the workflow sits
out the two day deadline and returns the draft marked timed out
(do not sit and watch that; the point is the code path). A timed
out draft and a rejected one both read as not published here, and
neither counts as a yes.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from temporalio.client import Client

from approval_timeout import ResearchWithApprovalDeadline
from patterns.models import ResearchRequest, ResearchResult
from patterns.worker import TASK_QUEUE


def result_line(result: ResearchResult) -> str:
    if "approval timed out" in result.summary:
        return f"timed out, not published: {result.topic}: {result.summary}"
    if result.approved:
        return f"approved: {result.topic}: {result.summary}"
    return f"not published: {result.topic}: {result.summary}"


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-approve", action="store_true")
    parser.add_argument("--topic", default="agent governance")
    args = parser.parse_args()

    client = await Client.connect(
        os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")
    )
    handle = await client.start_workflow(
        ResearchWithApprovalDeadline.run,
        ResearchRequest(topic=args.topic),
        id="research-approval-deadline-example",
        task_queue=TASK_QUEUE,
    )
    if not args.no_approve:
        await handle.signal(ResearchWithApprovalDeadline.approve, True)
    result = await handle.result()
    print(result_line(result))
    return 0 if result.approved else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
