"""Activities: the units of work that can fail, retry, and be observed.

Workflows never do I/O. Activities do. Keeping that line clean is what makes
the workflow history a faithful replay of what actually happened.
"""

from __future__ import annotations

import asyncio

from temporalio import activity

from .models import ResearchRequest, ResearchResult


async def gather_sources(request: ResearchRequest) -> list[str]:
    await asyncio.sleep(0)
    return request.sources or [f"source on {request.topic}"]


async def gather_sources_in_chunks(
    request: ResearchRequest, chunk_size: int = 2
) -> list[str]:
    """Fetch sources a few at a time, heartbeating between chunks.

    A fetch that pulls a lot of sources can run for a while, and without
    heartbeats Temporal cannot tell a slow fetch from a dead worker, so
    it kills and retries work that was actually fine. Heartbeat after
    each chunk and set a heartbeat_timeout on the call; the detail says
    how far it got, which is what you want in the event history when a
    fetch does die halfway.
    """
    sources = request.sources or [f"source on {request.topic}"]
    found: list[str] = []
    for start in range(0, len(sources), chunk_size):
        found.extend(sources[start : start + chunk_size])
        await asyncio.sleep(0)
        if activity.in_activity():
            activity.heartbeat(f"{len(found)}/{len(sources)} sources")
    return found


async def draft_summary(topic: str, sources: list[str]) -> ResearchResult:
    await asyncio.sleep(0)
    joined = "; ".join(sources)
    return ResearchResult(
        topic=topic,
        summary=f"Summary of {topic} based on: {joined}",
        citations=sources,
    )


async def draft_summary_in_chunks(
    topic: str, sources: list[str], chunk_size: int = 2
) -> ResearchResult:
    """Draft a summary a few sources at a time, heartbeating as it goes.

    A model call over a lot of sources is the slow step in this pipeline,
    and it has the same problem as a long fetch: no heartbeat, no way to
    tell slow from dead. Chunk the input, heartbeat the progress between
    chunks, and set heartbeat_timeout on the call site.
    """
    seen: list[str] = []
    for start in range(0, len(sources), chunk_size):
        seen.extend(sources[start : start + chunk_size])
        await asyncio.sleep(0)
        if activity.in_activity():
            activity.heartbeat(f"{len(seen)}/{len(sources)} sources drafted")
    return await draft_summary(topic, seen)


async def publish(result: ResearchResult) -> str:
    await asyncio.sleep(0)
    return f"published:{result.topic}"


# saga steps and their compensations. In a real system create_draft
# writes the draft row, announce posts to the channel, and the retract
# activities take those back down. Here they are stand ins with the
# same shape, so the workflow logic is what gets tested.

async def create_draft(result: ResearchResult) -> str:
    await asyncio.sleep(0)
    return f"draft:{result.topic}"


async def announce(result: ResearchResult) -> str:
    await asyncio.sleep(0)
    return f"announced:{result.topic}"


async def delete_draft(result: ResearchResult) -> str:
    await asyncio.sleep(0)
    return f"draft-deleted:{result.topic}"


async def retract_publish(result: ResearchResult) -> str:
    await asyncio.sleep(0)
    return f"retracted:{result.topic}"


async def retract_announcement(result: ResearchResult) -> str:
    await asyncio.sleep(0)
    return f"announcement-retracted:{result.topic}"
