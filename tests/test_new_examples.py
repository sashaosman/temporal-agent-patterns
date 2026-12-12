import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))

from approval_continue_as_new import rounds_left_after
from patterns.activities import draft_summary_in_chunks


def test_chunked_draft_covers_all_sources():
    result = asyncio.run(draft_summary_in_chunks("agents", ["s1", "s2", "s3"], chunk_size=2))
    assert result.topic == "agents"
    assert "s1" in result.summary and "s3" in result.summary
    assert result.citations == ["s1", "s2", "s3"]


def test_chunked_draft_empty_sources():
    result = asyncio.run(draft_summary_in_chunks("agents", []))
    assert result.summary.startswith("Summary of agents")


def test_rounds_left_after():
    assert rounds_left_after(5, None) == 4
    assert rounds_left_after(1, None) == 0
    assert rounds_left_after(5, True) == 0
    assert rounds_left_after(0, None) == 0
