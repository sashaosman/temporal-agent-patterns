import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))

from fanout_plain_approval_gate import should_fan_out


def test_only_an_explicit_yes_opens_the_plain_gate():
    assert should_fan_out(True) is True
    assert should_fan_out(False) is False


def test_no_answer_keeps_the_plain_gate_shut():
    # FanOutResearch fails whole when one branch fails, so starting
    # it on a maybe would be the expensive mistake in this repo
    assert should_fan_out(None) is False
