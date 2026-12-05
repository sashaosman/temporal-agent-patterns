from datetime import timedelta

import pytest

from patterns.policies import TIMEOUTS, retry_policy


def test_fetch_retries_more_than_publish():
    assert retry_policy("fetch").maximum_attempts > retry_policy("publish").maximum_attempts


def test_model_gets_the_longest_backoff():
    model = retry_policy("model")
    fetch = retry_policy("fetch")
    assert model.maximum_interval > fetch.maximum_interval
    assert model.initial_interval > fetch.initial_interval


def test_unknown_kind_is_an_error_not_a_default():
    with pytest.raises(ValueError):
        retry_policy("side_effects_forever")


def test_every_kind_has_a_timeout():
    for kind in ("fetch", "model", "publish"):
        assert TIMEOUTS[kind] > timedelta(0)
    # model calls are the slow ones, publish should be quick
    assert TIMEOUTS["model"] > TIMEOUTS["publish"]
