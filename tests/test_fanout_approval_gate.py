import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))

from fanout_approval_gate import should_fan_out


def test_only_an_explicit_yes_opens_the_gate():
    assert should_fan_out(True) is True
    assert should_fan_out(False) is False


def test_no_answer_is_not_a_yes():
    # the deadline passing leaves the decision as None, and None has
    # to keep the gate shut just like an explicit no does
    assert should_fan_out(None) is False
