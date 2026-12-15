"""Worker entry point: python -m patterns.worker

Expects a Temporal server reachable at TEMPORAL_ADDRESS (default
localhost:7233). Start one locally with: temporal server start-dev
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
from pathlib import Path

from temporalio.client import Client
from temporalio.worker import Worker

from .activities import (
    announce,
    create_draft,
    delete_draft,
    draft_summary,
    draft_summary_in_chunks,
    gather_sources,
    gather_sources_in_chunks,
    publish,
    retract_announcement,
    retract_publish,
)
from .workflows import (
    FanOutResearch,
    FanOutResearchPartial,
    PublishSaga,
    ResearchWithApproval,
    ScheduledDigest,
)

TASK_QUEUE = "agent-patterns"

CORE_WORKFLOWS = [
    ResearchWithApproval,
    FanOutResearch,
    FanOutResearchPartial,
    PublishSaga,
    ScheduledDigest,
]

# the example workflows worth running for real, file name to class name.
# publish_saga.py is a client script, not a workflow, so it is not here.
_EXAMPLE_WORKFLOWS = {
    "approval_continue_as_new": "ApprovalWaitContinueAsNew",
    "approval_timeout": "ResearchWithApprovalDeadline",
    "fanout_approval_gate": "FanOutResearchWithApproval",
    "fanout_plain_approval_gate": "FanOutPlainWithApproval",
    "model_heartbeat": "ResearchWithModelHeartbeat",
    "retry_and_timeout": "ResearchWithRetries",
    "saga_approval_deadline": "PublishSagaWithApproval",
}


def load_example_workflows() -> list:
    """Load the example workflow classes from the repo's examples folder.

    The examples live outside the installed package on purpose, they are
    meant to be read top to bottom. But a few of them are real workflows
    people will want to run, and until now starting one meant hand
    writing a worker for it. When the examples folder is not there (an
    installed wheel, say) this just returns nothing and the worker runs
    the core patterns on their own.
    """
    examples_dir = Path(__file__).resolve().parents[2] / "examples"
    if not examples_dir.is_dir():
        return []
    found = []
    for module_name, class_name in sorted(_EXAMPLE_WORKFLOWS.items()):
        path = examples_dir / f"{module_name}.py"
        if not path.exists():
            continue
        spec = importlib.util.spec_from_file_location(module_name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules.setdefault(module_name, module)
        spec.loader.exec_module(module)
        found.append(getattr(module, class_name))
    return found


def all_workflows() -> list:
    return [*CORE_WORKFLOWS, *load_example_workflows()]


async def main() -> None:
    client = await Client.connect(os.environ.get("TEMPORAL_ADDRESS", "localhost:7233"))
    worker = Worker(
        client,
        task_queue=TASK_QUEUE,
        workflows=all_workflows(),
        activities=[
            gather_sources,
            gather_sources_in_chunks,
            draft_summary,
            draft_summary_in_chunks,
            publish,
            create_draft,
            announce,
            delete_draft,
            retract_publish,
            retract_announcement,
        ],
    )
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
