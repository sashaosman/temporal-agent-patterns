"""Activity payloads shared by the example workflows.

In a real deployment these would call model APIs, tools, and services. Here
they are deterministic stand ins so the workflow logic can be read, tested,
and run against a local Temporal server without external dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ResearchRequest:
    topic: str
    depth: int = 2
    sources: list[str] = field(default_factory=list)


@dataclass
class ResearchResult:
    topic: str
    summary: str
    citations: list[str] = field(default_factory=list)
    approved: bool = False
