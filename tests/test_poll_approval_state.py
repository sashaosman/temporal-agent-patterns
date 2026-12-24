import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from poll_approval_state import decided, exit_code_for, watch


class FakeHandle:
    def __init__(self, states):
        self._states = list(states)
        self.calls = 0

    async def query(self, _query):
        self.calls += 1
        if len(self._states) > 1:
            return self._states.pop(0)
        return self._states[0]


async def _no_sleep(_seconds):
    return None


def test_watch_stops_once_the_wait_decides():
    handle = FakeHandle(["pending", "pending", "approved"])
    state = asyncio.run(watch(handle, max_polls=10, sleep=_no_sleep))
    assert state == "approved"
    assert handle.calls == 3


def test_watch_gives_up_pending_after_the_polls_run_out():
    handle = FakeHandle(["pending"])
    state = asyncio.run(watch(handle, max_polls=3, sleep=_no_sleep))
    assert state == "pending"
    assert handle.calls == 3
    assert exit_code_for(state) == 2


def test_decided_and_exit_codes_keep_the_outcomes_apart():
    assert not decided("pending")
    assert decided("approved") and decided("rejected")
    assert exit_code_for("approved") == 0
    assert exit_code_for("rejected") == 1
