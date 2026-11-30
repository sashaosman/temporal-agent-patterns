"""Activities: the units of work that can fail, retry, and be observed.

Workflows never do I/O. Activities do. Keeping that line clean is what makes
the workflow history a faithful replay of what actually happened.
"""

from __future__ import annotations

import asyncio

from .models import ResearchRequest, ResearchResult


async def gather_sources(request: ResearchRequest) -> list[str]:
    await asyncio.sleep(0)
    return request.sources or [f"source on {request.topic}"]


async def draft_summary(topic: str, sources: list[str]) -> ResearchResult:
    await asyncio.sleep(0)
    joined = "; ".join(sources)
    return ResearchResult(
        topic=topic,
        summary=f"Summary of {topic} based on: {joined}",
        citations=sources,
    )


async def publish(result: ResearchResult) -> str:
    await asyncio.sleep(0)
    return f"published:{result.topic}"
