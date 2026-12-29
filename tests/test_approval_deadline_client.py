import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from approval_deadline_client import result_line
from patterns.models import ResearchResult


def test_result_line_marks_an_approved_result():
    result = ResearchResult(topic="agent governance", summary="a draft", approved=True)
    assert result_line(result).startswith("approved: agent governance")


def test_result_line_keeps_a_timed_out_draft_apart():
    # the workflow appends the timeout note to the summary and leaves
    # approved false; the client has to say timed out, not just
    # not published, so a reader can tell a missed deadline from a no
    result = ResearchResult(
        topic="agent governance",
        summary="a draft (approval timed out, not published)",
        approved=False,
    )
    line = result_line(result)
    assert line.startswith("timed out, not published: agent governance")


def test_result_line_rejected_is_not_published():
    result = ResearchResult(topic="agent governance", summary="a draft", approved=False)
    assert result_line(result).startswith("not published: agent governance")
