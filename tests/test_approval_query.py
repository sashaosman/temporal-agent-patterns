from patterns.workflows import ResearchWithApproval


def test_state_starts_pending():
    assert ResearchWithApproval().approval_state() == "pending"


def test_state_after_approval_and_rejection():
    yes = ResearchWithApproval()
    yes.approve(True)
    assert yes.approval_state() == "approved"

    no = ResearchWithApproval()
    no.approve(False)
    assert no.approval_state() == "rejected"
