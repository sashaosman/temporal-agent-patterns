"""Example: watch the fan-out approval gate from the client.

The gate workflow (fanout_approval_gate.py) sits in front of the
partial fan-out and answers the same approval_state query as the
other approval waits. So if someone else started the gated run, or
you closed the terminal after starting it, you do not need the
original client to find out whether the branches ever ran: reconnect
by workflow id and poll the query.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/poll_fanout_gate.py --id gated-fanout-example

Exit codes match poll_approval_state.py: 0 when the gate opened,
1 when it was rejected, 2 when the polls ran out while the gate was
still pending. Still pending is not a no, it just means nobody had
answered yet in the window you watched, and no branch has started
either way until the gate decides.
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


from polling import decided, exit_code_for
from polling import watch as _watch


async def watch(handle, max_polls: int = 30, interval: float = 1.0, sleep=asyncio.sleep):
    """Poll this workflow's approval_state; the loop lives in polling.py."""
    return await _watch(
        handle, FanOutResearchWithApproval.approval_state,
        max_polls=max_polls, interval=interval, sleep=sleep,
    )


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", default="gated-fanout-example")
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
        print("gate opened, the fan-out is running or done")
    elif state == "rejected":
        print("gate stayed shut, no branches started")
    return exit_code_for(state)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
