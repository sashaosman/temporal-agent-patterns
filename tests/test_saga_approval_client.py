import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from saga_approval_client import result_lines


def test_result_lines_for_a_published_run():
    lines = result_lines(["draft created", "published", "announced"])
    assert lines[-1] == "3 steps completed"


def test_result_lines_says_the_gate_stayed_shut():
    lines = result_lines(["draft created", "not published (no approval)"])
    assert "gate stayed shut" in lines[-1]
