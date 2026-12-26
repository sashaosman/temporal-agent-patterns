"""Shared polling for the approval_state examples.

poll_approval_state.py and poll_fanout_gate.py used to carry the
same loop twice: poll the query, stop when it stops saying pending,
exit 0 on approved, 1 on rejected, 2 when the polls run out while
still pending. The workflows differ, the watching does not, so the
loop lives here once and each example binds it to its own workflow's
query. Still pending is not a no; it means nobody had answered yet
in the window you watched.
"""

from __future__ import annotations

import asyncio


def decided(state: str) -> bool:
    return state != "pending"


def exit_code_for(state: str) -> int:
    if state == "approved":
        return 0
    if state == "rejected":
        return 1
    return 2


async def watch(
    handle, query, max_polls: int = 30, interval: float = 1.0, sleep=asyncio.sleep
):
    """Poll `query` on `handle` until it decides or polls run out.

    Returns the last state seen. Sleep is injectable so tests do not
    wait on a real clock.
    """
    state = "pending"
    for attempt in range(max_polls):
        state = await handle.query(query)
        if decided(state):
            break
        if attempt + 1 < max_polls:
            await sleep(interval)
    return state
