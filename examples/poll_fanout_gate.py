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


def decided(state: str) -> bool:
    return state != "pending"


def exit_code_for(state: str) -> int:
    if state == "approved":
        return 0
    if state == "rejected":
        return 1
    return 2


async def watch(handle, max_polls: int = 30, interval: float = 1.0, sleep=asyncio.sleep):
    """Poll the gate's approval_state until it decides or polls run out.

    Returns the last state seen. Sleep is injectable so tests do not
    wait on a real clock.
    """
    state = "pending"
    for attempt in range(max_polls):
        state = await handle.query(FanOutResearchWithApproval.approval_state)
        if decided(state):
            break
        if attempt + 1 < max_polls:
            await sleep(interval)
    return state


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
