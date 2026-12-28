import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from approval_timeout import ResearchWithApprovalDeadline
from poll_approval_deadline import decided, exit_code_for, watch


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


def test_deadline_state_starts_pending():
    assert ResearchWithApprovalDeadline().approval_state() == "pending"


def test_deadline_state_after_decisions():
    yes = ResearchWithApprovalDeadline(); yes.approve(True)
    assert yes.approval_state() == "approved"
    no = ResearchWithApprovalDeadline(); no.approve(False)
    assert no.approval_state() == "rejected"


def test_watch_stops_when_the_deadline_gate_decides():
    handle = FakeHandle(["pending", "approved"])
    assert asyncio.run(watch(handle, max_polls=10, sleep=_no_sleep)) == "approved"
    assert handle.calls == 2


def test_watch_pending_exit_code():
    handle = FakeHandle(["pending"])
    state = asyncio.run(watch(handle, max_polls=3, sleep=_no_sleep))
    assert state == "pending" and exit_code_for(state) == 2
    assert not decided(state)
