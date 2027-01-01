import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from start_and_watch_saga_approval import start_and_watch


class FakeHandle:
    def __init__(self, states):
        self._states = list(states)
        self.signals = []
        self.calls = 0

    async def signal(self, _signal, value):
        self.signals.append(value)

    async def query(self, _query):
        self.calls += 1
        if len(self._states) > 1:
            return self._states.pop(0)
        return self._states[0]


async def _no_sleep(_seconds):
    return None


def test_start_and_watch_saga_sends_approval_and_watches_it_land():
    handle = FakeHandle(["pending", "approved"])
    state = asyncio.run(start_and_watch(handle, max_polls=10, sleep=_no_sleep))
    assert state == "approved"
    assert handle.signals == [True]
    assert handle.calls == 2


def test_start_and_watch_saga_without_approval_stays_pending():
    handle = FakeHandle(["pending"])
    state = asyncio.run(
        start_and_watch(handle, approve=False, max_polls=3, sleep=_no_sleep)
    )
    assert state == "pending"
    assert handle.signals == []
