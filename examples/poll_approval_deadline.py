"""Example: watch the approval deadline wait from the client.

ResearchWithApprovalDeadline now answers the same approval_state
query as the other approval workflows. That matters most here: the
whole point of the deadline is that nobody has to sit on the run,
so checking in from the client is how a reviewer tells a draft
that is still waiting from one that already timed out.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/poll_approval_deadline.py --id approval-deadline-example

Exit codes match the other polling examples: 0 approved, 1
rejected, 2 still pending when the polls ran out.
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

from polling import decided, exit_code_for
from polling import watch as _watch


async def watch(handle, max_polls: int = 30, interval: float = 1.0, sleep=asyncio.sleep):
    """Poll this workflow's approval_state; the loop lives in polling.py."""
    return await _watch(
        handle, ResearchWithApprovalDeadline.approval_state,
        max_polls=max_polls, interval=interval, sleep=sleep,
    )


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", default="approval-deadline-example")
    parser.add_argument("--polls", type=int, default=30)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()

    client = await Client.connect(
        os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")
    )
    handle = client.get_workflow_handle(args.id)
    state = await watch(handle, max_polls=args.polls, interval=args.interval)
    print(f"approval_state: {state}")
    if state == "approved":
        print("gate opened, the draft is going out")
    elif state == "rejected":
        print("gate stayed shut, or the deadline passed with no answer")
    return exit_code_for(state)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
