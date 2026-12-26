import sys
import types

import pytest

from patterns.fanout import BranchResult
from patterns.models import ResearchResult
from patterns.tracing import branch_attributes, tracing_interceptor


def test_branch_attributes_count_the_outcome():
    branches = [
        BranchResult(
            topic="agent identity",
            result=ResearchResult(topic="agent identity", summary="who is calling"),
        ),
        BranchResult(topic="audit trails", error="TimeoutError: fetch gave up"),
    ]
    attrs = branch_attributes(branches)
    assert attrs["fanout.branches"] == 2
    assert attrs["fanout.succeeded"] == 1
    assert attrs["fanout.failed"] == 1
    assert attrs["fanout.failed_topics"] == "audit trails"


def test_branch_attributes_empty_fanout():
    attrs = branch_attributes([])
    assert attrs["fanout.branches"] == 0
    assert attrs["fanout.failed_topics"] == ""


def test_tracing_interceptor_builds_the_sdk_class(monkeypatch):
    # a stand in for temporalio.contrib.opentelemetry, so the test
    # needs neither a server nor the OTel packages installed
    sentinel = object()
    contrib = types.ModuleType("temporalio.contrib.opentelemetry")
    contrib.TracingInterceptor = lambda: sentinel
    monkeypatch.setitem(sys.modules, "temporalio.contrib.opentelemetry", contrib)
    assert tracing_interceptor() is sentinel


def test_tracing_interceptor_names_the_extra_when_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "temporalio.contrib.opentelemetry", None)
    with pytest.raises(ImportError, match="tracing"):
        tracing_interceptor()
