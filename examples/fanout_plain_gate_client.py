"""Example: drive the plain fan-out gate from the client side.

fanout_plain_approval_gate.py is the workflow: it waits for an
approve signal and only then starts FanOutResearch. This is the
other half someone actually runs. It starts the gated workflow,
sends the approval, and prints one line per topic that came back.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/fanout_plain_gate_client.py

Pass --no-approve to watch the gate stay shut: the workflow
returns an empty list once the wait gives up (the deadline is two
days, so do not sit and watch that one; the point is the code path,
not the wait). An empty result from this client means the run
never started, which reads very differently from a fan-out that
ran and failed, so the client says so out loud.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from temporalio.client import Client

from fanout_plain_approval_gate import FanOutPlainWithApproval
from patterns.models import ResearchResult
from patterns.worker import TASK_QUEUE

TOPICS = ["agent identity", "tool permissions", "audit trails"]


def result_lines(results: list[ResearchResult]) -> list[str]:
    if not results:
        return ["gate stayed shut: no fan-out ran, nothing to report"]
    lines = [f"ok    {r.topic}: {r.summary}" for r in results]
    lines.append(f"{len(results)} topics researched")
    return lines


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-approve", action="store_true")
    args = parser.parse_args()

    client = await Client.connect(
        os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")
    )
    handle = await client.start_workflow(
        FanOutPlainWithApproval.run,
        TOPICS,
        id="research-plain-gate-example",
        task_queue=TASK_QUEUE,
    )
    if not args.no_approve:
        await handle.signal(FanOutPlainWithApproval.approve, True)
    results = await handle.result()
    for line in result_lines(results):
        print(line)
    return 0 if results else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
