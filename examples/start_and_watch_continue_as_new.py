"""Example: start the continue-as-new approval wait and watch it decide.

approval_wait_client.py starts the wait and blocks on the result,
and poll_continue_as_new.py watches a wait somebody else started.
This one does both halves in one run: it starts the workflow,
sends the approval, then polls approval_state until it decides, so
you can see the gate open instead of just reading the final result.

    temporal server start-dev
    python -m patterns.worker          # in another terminal
    python examples/start_and_watch_continue_as_new.py

Pass --no-approve to watch a gate nobody opens: the polls run out
while it is still pending and the exit code says so (2), rather
than blocking on a result that is rounds away. One catch from the
watcher applies here too: right after a continue-as-new the state
reads pending again for that round, so a short poll window can end
pending even though the wait is healthy.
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
from approval_wait_client import result_line
from patterns.models import ResearchRequest
from patterns.worker import TASK_QUEUE

from polling import decided, exit_code_for
from polling import watch as _watch


async def start_and_watch(handle, approve: bool = True, max_polls: int = 30,
                          interval: float = 1.0, sleep=asyncio.sleep) -> str:
    """Send the approval (unless told not to), then poll until it decides."""
    if approve:
        await handle.signal(ApprovalWaitContinueAsNew.approve, True)
    return await _watch(
        handle, ApprovalWaitContinueAsNew.approval_state,
        max_polls=max_polls, interval=interval, sleep=sleep,
    )


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-approve", action="store_true")
    parser.add_argument("--topic", default="agent audit trails")
    parser.add_argument("--polls", type=int, default=30)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()

    client = await Client.connect(
        os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")
    )
    handle = await client.start_workflow(
        ApprovalWaitContinueAsNew.run,
        args=[ResearchRequest(topic=args.topic), 5],
        id="research-approval-wait-watch-example",
        task_queue=TASK_QUEUE,
    )
    state = await start_and_watch(
        handle, approve=not args.no_approve,
        max_polls=args.polls, interval=args.interval,
    )
    print(f"approval_state: {state}")
    if not decided(state):
        print("still waiting: nobody has answered yet, the wait carries on")
        return exit_code_for(state)
    result = await handle.result()
    print(result_line(result))
    return exit_code_for(state)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
