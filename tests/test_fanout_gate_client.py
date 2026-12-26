import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fanout_gate_client import branch_lines
from patterns.fanout import BranchResult
from patterns.models import ResearchResult


def test_branch_lines_one_per_branch_plus_a_count():
    branches = [
        BranchResult(
            topic="agent identity",
            result=ResearchResult(topic="agent identity", summary="who is calling"),
        ),
        BranchResult(topic="audit trails", error="TimeoutError: fetch gave up"),
    ]
    lines = branch_lines(branches)
    assert lines[0].startswith("ok    agent identity")
    assert lines[1].startswith("fail  audit trails")
    assert lines[-1] == "1 of 2 branches succeeded"


def test_branch_lines_says_the_gate_stayed_shut_when_empty():
    # an empty list here means approval never came, not that every
    # branch failed; the wording has to keep those apart
    lines = branch_lines([])
    assert len(lines) == 1
    assert "gate stayed shut" in lines[0]
