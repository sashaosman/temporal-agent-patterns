"""Example: watch the saga approval gate from the client.

PublishSagaWithApproval now answers the same approval_state query
as the research workflows, so a run someone else started can be
watched the same way: reconnect by workflow id and poll, instead of
guessing whether the draft is still waiting.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/poll_saga_approval.py --id saga-approval-example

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

from saga_approval_deadline import PublishSagaWithApproval

from polling import decided, exit_code_for
from polling import watch as _watch


async def watch(handle, max_polls: int = 30, interval: float = 1.0, sleep=asyncio.sleep):
    """Poll this workflow's approval_state; the loop lives in polling.py."""
    return await _watch(
        handle, PublishSagaWithApproval.approval_state,
        max_polls=max_polls, interval=interval, sleep=sleep,
    )


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", default="saga-approval-example")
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
        print("gate opened, the saga is publishing")
    elif state == "rejected":
        print("gate stayed shut, the draft is being taken down")
    return exit_code_for(state)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
