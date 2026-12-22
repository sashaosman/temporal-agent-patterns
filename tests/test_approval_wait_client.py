import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from approval_wait_client import result_line
from patterns.models import ResearchResult


def test_result_line_marks_an_approved_result():
    result = ResearchResult(
        topic="agent audit trails", summary="what happened", approved=True
    )
    line = result_line(result)
    assert line.startswith("approved: agent audit trails")


def test_result_line_keeps_an_unanswered_wait_unpublished():
    # the workflow marks a wait that ran out in the summary and leaves
    # approved false; the client wording has to keep that apart from
    # an approval, not dress it up as one
    result = ResearchResult(
        topic="agent audit trails",
        summary="draft (approval never arrived, not published)",
        approved=False,
    )
    line = result_line(result)
    assert line.startswith("not published: agent audit trails")
    assert "not published" in line
