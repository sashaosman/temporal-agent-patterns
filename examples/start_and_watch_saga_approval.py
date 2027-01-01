"""Example: start the saga approval workflow and watch its gate decide.

saga_approval_client.py starts the workflow and blocks on the
result, and poll_saga_approval.py watches a run somebody else
started. This one does both halves: it starts PublishSagaWithApproval,
sends the approval, then polls approval_state until it decides, so
you can see the gate answer before the saga finishes publishing
or compensating.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/start_and_watch_saga_approval.py

Pass --no-approve to watch a gate nobody opens: the polls run out
while it is still pending and the exit code says so (2), rather
than blocking on a result that only lands when the deadline does.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from temporalio.client import Client

from patterns.worker import TASK_QUEUE
from saga_approval_client import RESULT, result_lines
from saga_approval_deadline import PublishSagaWithApproval

from polling import decided, exit_code_for
from polling import watch as _watch


async def start_and_watch(handle, approve: bool = True, max_polls: int = 30,
                          interval: float = 1.0, sleep=asyncio.sleep) -> str:
    """Send the approval (unless told not to), then poll until it decides."""
    if approve:
        await handle.signal(PublishSagaWithApproval.approve, True)
    return await _watch(
        handle, PublishSagaWithApproval.approval_state,
        max_polls=max_polls, interval=interval, sleep=sleep,
    )


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-approve", action="store_true")
    parser.add_argument("--polls", type=int, default=30)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()

    client = await Client.connect(
        os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")
    )
    handle = await client.start_workflow(
        PublishSagaWithApproval.run,
        RESULT,
        id="publish-saga-approval-watch-example",
        task_queue=TASK_QUEUE,
    )
    state = await start_and_watch(
        handle, approve=not args.no_approve,
        max_polls=args.polls, interval=args.interval,
    )
    print(f"approval_state: {state}")
    if not decided(state):
        print("still waiting: nobody has answered yet, the draft stays parked")
        return exit_code_for(state)
    done = await handle.result()
    for line in result_lines(done):
        print(line)
    return exit_code_for(state)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
