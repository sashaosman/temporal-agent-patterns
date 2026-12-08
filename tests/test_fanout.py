import pytest

from patterns.fanout import collect_branch, collect_branches, failed, succeeded
from patterns.models import ResearchResult


def result(topic: str) -> ResearchResult:
    return ResearchResult(topic=topic, summary=f"notes on {topic}")


def test_successful_branch():
    branch = collect_branch("quotas", result("quotas"))
    assert branch.ok
    assert branch.result.summary == "notes on quotas"
    assert branch.error is None


def test_failed_branch_keeps_the_error():
    branch = collect_branch("quotas", TimeoutError("timed out after 30s"))
    assert not branch.ok
    assert branch.result is None
    assert "TimeoutError" in branch.error
    assert "timed out" in branch.error


def test_mixed_outcomes_split_cleanly():
    branches = collect_branches(
        ["a", "b", "c"],
        [result("a"), RuntimeError("boom"), result("c")],
    )
    assert [r.topic for r in succeeded(branches)] == ["a", "c"]
    assert [b.topic for b in failed(branches)] == ["b"]


def test_all_branches_failing_is_still_a_result():
    branches = collect_branches(["a"], [ValueError("nope")])
    assert succeeded(branches) == []
    assert len(failed(branches)) == 1


def test_count_mismatch_is_a_bug_not_a_branch_failure():
    with pytest.raises(ValueError):
        collect_branches(["a", "b"], [result("a")])


def test_unexpected_outcome_type_raises():
    with pytest.raises(TypeError):
        collect_branch("a", "just a string")
