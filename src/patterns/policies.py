"""Retry and timeout presets for agent activities.

Agent activities fail in different ways and one retry policy does not fit
all of them. A source fetch is flaky and cheap, so retry it quickly and
often. A model call is slow and costs money, so give it room and do not
hammer it. Publishing is the one you least want to run twice, so it gets
the fewest attempts and the caller is expected to make it idempotent.

These presets exist so a workflow reads like a policy decision instead of
a pile of magic numbers copied from the last workflow someone wrote.
"""

from __future__ import annotations

from datetime import timedelta

from temporalio.common import RetryPolicy

# start_to_close budgets, by activity kind
TIMEOUTS: dict[str, timedelta] = {
    "fetch": timedelta(minutes=5),
    "model": timedelta(minutes=10),
    "publish": timedelta(minutes=2),
}


def retry_policy(kind: str) -> RetryPolicy:
    """kind is one of: fetch, model, publish."""
    if kind == "fetch":
        return RetryPolicy(
            initial_interval=timedelta(seconds=2),
            backoff_coefficient=2.0,
            maximum_interval=timedelta(minutes=1),
            maximum_attempts=5,
        )
    if kind == "model":
        return RetryPolicy(
            initial_interval=timedelta(seconds=10),
            backoff_coefficient=2.0,
            maximum_interval=timedelta(minutes=5),
            maximum_attempts=3,
        )
    if kind == "publish":
        # keep this low. if publish is not idempotent on the receiving
        # side, retries turn one announcement into three
        return RetryPolicy(
            initial_interval=timedelta(seconds=5),
            backoff_coefficient=2.0,
            maximum_interval=timedelta(minutes=1),
            maximum_attempts=2,
        )
    raise ValueError(f"unknown activity kind: {kind!r} (want fetch, model, or publish)")
