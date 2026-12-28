import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from poll_saga_approval import decided, exit_code_for, watch
from saga_approval_deadline import PublishSagaWithApproval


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


def test_saga_approval_state_starts_pending():
    assert PublishSagaWithApproval().approval_state() == "pending"


def test_saga_approval_state_after_decisions():
    yes = PublishSagaWithApproval(); yes.approve(True)
    assert yes.approval_state() == "approved"
    no = PublishSagaWithApproval(); no.approve(False)
    assert no.approval_state() == "rejected"


def test_watch_stops_when_the_saga_gate_decides():
    handle = FakeHandle(["pending", "approved"])
    assert asyncio.run(watch(handle, max_polls=10, sleep=_no_sleep)) == "approved"
    assert handle.calls == 2


def test_watch_pending_exit_code():
    handle = FakeHandle(["pending"])
    state = asyncio.run(watch(handle, max_polls=3, sleep=_no_sleep))
    assert state == "pending" and exit_code_for(state) == 2
    assert not decided(state)
