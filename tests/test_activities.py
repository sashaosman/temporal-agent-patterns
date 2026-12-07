"""The activity logic is plain async Python, so it can be unit tested
without a Temporal server. The workflows themselves are covered by the
time skipping test server in integration tests (not in this package).
"""

import asyncio

from patterns.activities import (
    draft_summary,
    gather_sources,
    gather_sources_in_chunks,
    publish,
)
from patterns.models import ResearchRequest


def test_gather_sources_defaults():
    sources = asyncio.run(gather_sources(ResearchRequest(topic="agent governance")))
    assert sources and "agent governance" in sources[0]


def test_draft_summary_carries_citations():
    result = asyncio.run(draft_summary("quotas", ["a", "b"]))
    assert result.citations == ["a", "b"]
    assert "quotas" in result.summary


def test_chunked_fetch_returns_everything_in_order():
    request = ResearchRequest(topic="quotas", sources=["a", "b", "c", "d", "e"])
    sources = asyncio.run(gather_sources_in_chunks(request, chunk_size=2))
    assert sources == ["a", "b", "c", "d", "e"]


def test_chunked_fetch_defaults_like_the_plain_one():
    sources = asyncio.run(
        gather_sources_in_chunks(ResearchRequest(topic="agent governance"))
    )
    assert sources and "agent governance" in sources[0]


def test_publish_returns_reference():
    result = asyncio.run(draft_summary("quotas", ["a"]))
    assert asyncio.run(publish(result)) == "published:quotas"
