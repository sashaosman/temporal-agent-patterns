"""Example: watch the continue-as-new approval wait from the client.

ApprovalWaitContinueAsNew answers the same approval_state query as
the research workflows, so a long wait someone else started can be
watched the same way: reconnect by workflow id and poll. One catch
worth knowing: the query only sees the current run, so right after
a continue-as-new the state reads pending again until that run
finishes or gets its own answer.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/poll_continue_as_new.py --id approval-wait-example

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

from approval_continue_as_new import ApprovalWaitContinueAsNew

from polling import decided, exit_code_for
from polling import watch as _watch


async def watch(handle, max_polls: int = 30, interval: float = 1.0, sleep=asyncio.sleep):
    """Poll this workflow's approval_state; the loop lives in polling.py."""
    return await _watch(
        handle, ApprovalWaitContinueAsNew.approval_state,
        max_polls=max_polls, interval=interval, sleep=sleep,
    )


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", default="approval-wait-example")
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
        print("gate opened, the draft can publish")
    elif state == "rejected":
        print("gate stayed shut, nothing publishes")
    return exit_code_for(state)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
