import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))

from partial_fanout import report_lines

from patterns.fanout import BranchResult
from patterns.models import ResearchResult


def test_report_lines_marks_each_branch():
    branches = [
        BranchResult(topic="identity", result=ResearchResult(topic="identity", summary="who is calling")),
        BranchResult(topic="audit", error="ActivityError: gather timed out"),
    ]
    lines = report_lines(branches)
    assert lines[0] == "ok    identity: who is calling"
    assert lines[1] == "fail  audit: ActivityError: gather timed out"
    assert lines[2] == "1 of 2 branches succeeded"


def test_report_lines_all_ok():
    branches = [
        BranchResult(topic="identity", result=ResearchResult(topic="identity", summary="s"))
    ]
    assert report_lines(branches)[-1] == "1 of 1 branches succeeded"
