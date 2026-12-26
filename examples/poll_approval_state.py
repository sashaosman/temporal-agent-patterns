"""Example: watch an approval wait from the client by polling its query.

approval_wait_client.py starts a workflow and waits for the result.
Sometimes you did not start it, or you closed the terminal, and all you
have is the workflow id. Both approval workflows answer the same
approval_state query, so this reconnects to a running wait and polls
that query until it stops saying pending.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/poll_approval_state.py --id research-approval-wait-example

It prints each state it sees and exits 0 on approved, 1 on rejected,
and 2 if it gave up polling while the wait was still pending. Giving
up polling is not a rejection, it just means nobody had answered yet
in the window you watched.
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
    parser.add_argument("--id", default="research-approval-wait-example")
    parser.add_argument("--polls", type=int, default=30)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()

    client = await Client.connect(
        os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")
    )
    handle = client.get_workflow_handle(args.id)
    state = await watch(handle, max_polls=args.polls, interval=args.interval)
    print(f"approval_state: {state}")
    return exit_code_for(state)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
