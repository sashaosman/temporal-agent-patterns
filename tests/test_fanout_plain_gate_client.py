import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fanout_plain_gate_client import result_lines
from patterns.models import ResearchResult


def test_result_lines_one_per_topic_plus_a_count():
    results = [
        ResearchResult(topic="agent identity", summary="who is calling"),
        ResearchResult(topic="audit trails", summary="what happened"),
    ]
    lines = result_lines(results)
    assert lines[0].startswith("ok    agent identity")
    assert lines[-1] == "2 topics researched"


def test_result_lines_says_the_gate_stayed_shut_when_empty():
    # an empty list here means approval never came, not that every
    # branch failed; the wording has to keep those apart
    lines = result_lines([])
    assert len(lines) == 1
    assert "gate stayed shut" in lines[0]
