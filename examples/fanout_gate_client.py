"""Example: drive the partial fan-out gate from the client side.

fanout_approval_gate.py is the workflow: it waits for an approve
signal and only then starts FanOutResearchPartial as a child. This
is the other half someone actually runs. It starts the gated
workflow, sends the approval, and prints one line per branch that
came back, the same report partial_fanout.py prints for an ungated
run.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/fanout_gate_client.py

Pass --no-approve to watch the gate stay shut: the workflow returns
an empty branch list once the wait gives up (the deadline is two
days, so do not sit and watch that one; the point is the code path,
not the wait). An empty result here means the run never started,
which is not the same as a fan-out where every branch failed, so
the client says so out loud. A branch that failed after the gate
opened also exits nonzero, same rule as the ungated client: a half
finished fan-out is not a clean run.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from temporalio.client import Client

from fanout_approval_gate import FanOutResearchWithApproval
from patterns.fanout import BranchResult, failed, succeeded
from patterns.worker import TASK_QUEUE

TOPICS = ["agent identity", "tool permissions", "audit trails"]


def branch_lines(branches: list[BranchResult]) -> list[str]:
    if not branches:
        return ["gate stayed shut: no fan-out ran, nothing to report"]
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-approve", action="store_true")
    args = parser.parse_args()

    client = await Client.connect(
        os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")
    )
    handle = await client.start_workflow(
        FanOutResearchWithApproval.run,
        TOPICS,
        id="research-gated-fanout-example",
        task_queue=TASK_QUEUE,
    )
    if not args.no_approve:
        await handle.signal(FanOutResearchWithApproval.approve, True)
    branches = await handle.result()
    for line in branch_lines(branches):
        print(line)
    if not branches:
        return 1
    return 1 if failed(branches) else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
