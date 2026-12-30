import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from poll_continue_as_new import decided, exit_code_for, watch
from approval_continue_as_new import ApprovalWaitContinueAsNew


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


def test_continue_as_new_state_starts_pending():
    assert ApprovalWaitContinueAsNew().approval_state() == "pending"


def test_watch_stops_when_the_wait_decides():
    handle = FakeHandle(["pending", "pending", "approved"])
    assert asyncio.run(watch(handle, max_polls=10, sleep=_no_sleep)) == "approved"
    assert handle.calls == 3


def test_watch_pending_exit_code():
    handle = FakeHandle(["pending"])
    state = asyncio.run(watch(handle, max_polls=3, sleep=_no_sleep))
    assert state == "pending" and exit_code_for(state) == 2
    assert not decided(state)
