"""OpenTelemetry wiring for these patterns.

Temporal's Python SDK (https://github.com/temporalio/sdk-python,
MIT License) ships an OpenTelemetry integration in
``temporalio.contrib.opentelemetry``: pass its TracingInterceptor
where you connect the client and spans follow workflow and activity
calls across the server. OpenTelemetry itself
(https://github.com/open-telemetry/opentelemetry-python, Apache
License 2.0) is the collector side those spans land in.

This module holds the parts that do not need a server or the OTel
packages installed: the attribute dict for a finished fan-out, in
the flat scalar shape span attributes take, and a factory that
builds the interceptor with the import done lazily, so importing
the patterns never requires the ``tracing`` extra. No upstream code
is copied or vendored here; the factory returns Temporal's own
interceptor class.
"""

from __future__ import annotations

from .fanout import BranchResult, failed, succeeded


def branch_attributes(branches: list[BranchResult]) -> dict:
    """Span attributes summarising a finished fan-out.

    One branch failing is a judgement call for the caller, but for
    a trace it is just a fact: how many branches ran, how many
    landed, and which topics failed. Attribute values stay scalar,
    as span attributes have to be; the failed topics ride as one
    comma joined string for the same reason.
    """
    missed = failed(branches)
    return {
        "fanout.branches": len(branches),
        "fanout.succeeded": len(succeeded(branches)),
        "fanout.failed": len(missed),
        "fanout.failed_topics": ",".join(b.topic for b in missed),
    }


def tracing_interceptor():
    """Build Temporal's OpenTelemetry TracingInterceptor.

    The import is lazy and the error names the fix, because the
    interceptor needs the OpenTelemetry packages, which are an
    optional extra here, not a dependency of the patterns.
    """
    try:
        from temporalio.contrib.opentelemetry import TracingInterceptor
    except ImportError as exc:
        raise ImportError(
            "tracing needs the OpenTelemetry packages: "
            "pip install temporal-agent-patterns[tracing]"
        ) from exc
    return TracingInterceptor()
