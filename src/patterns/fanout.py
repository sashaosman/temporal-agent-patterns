"""Collecting fan-out results without letting one branch sink the rest.

Plain asyncio.gather raises on the first failure, which is the wrong
default for research style fan-out: if one subtopic times out you still
want the other nine. gather with return_exceptions=True hands you the
failures as values instead, and collect_branch turns each outcome into
a BranchResult so the caller can see what failed and decide whether
what is left is enough.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import ResearchResult


@dataclass
class BranchResult:
    topic: str
    result: ResearchResult | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def collect_branch(topic: str, outcome: object) -> BranchResult:
    """Turn one gathered outcome into a BranchResult.

    `outcome` is whatever gather produced for this branch: a
    ResearchResult on success, or the exception instance when
    return_exceptions=True. Anything else is a programming error in
    the workflow, not a branch failure, so it raises.
    """
    if isinstance(outcome, BaseException):
        return BranchResult(topic=topic, error=f"{type(outcome).__name__}: {outcome}")
    if isinstance(outcome, ResearchResult):
        return BranchResult(topic=topic, result=outcome)
    raise TypeError(f"unexpected branch outcome for {topic!r}: {outcome!r}")


def collect_branches(
    topics: list[str], outcomes: list[object]
) -> list[BranchResult]:
    if len(topics) != len(outcomes):
        raise ValueError(
            f"got {len(outcomes)} outcomes for {len(topics)} topics; "
            "gather should return exactly one per branch"
        )
    return [collect_branch(t, o) for t, o in zip(topics, outcomes)]


def succeeded(branches: list[BranchResult]) -> list[ResearchResult]:
    return [b.result for b in branches if b.ok and b.result is not None]


def failed(branches: list[BranchResult]) -> list[BranchResult]:
    return [b for b in branches if not b.ok]
