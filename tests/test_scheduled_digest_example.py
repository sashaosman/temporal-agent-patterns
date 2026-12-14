import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))

from scheduled_digest import digest_workflow_id


def test_digest_workflow_id_slugs_the_topic():
    assert digest_workflow_id("agent governance") == "scheduled-digest-agent-governance"


def test_digest_workflow_id_ignores_case_and_extra_space():
    assert digest_workflow_id("Agent  Governance") == digest_workflow_id("agent governance")
