import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "examples"))

from approval_continue_as_new import ApprovalWaitContinueAsNew


def test_approval_state_starts_pending():
    assert ApprovalWaitContinueAsNew().approval_state() == "pending"


def test_approval_state_after_a_yes():
    wf = ApprovalWaitContinueAsNew()
    wf.approve(True)
    assert wf.approval_state() == "approved"


def test_approval_state_after_a_no():
    wf = ApprovalWaitContinueAsNew()
    wf.approve(False)
    assert wf.approval_state() == "rejected"
