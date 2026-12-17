"""The fake provider used by the tests."""

import pytest

from miyagi.llm.fake import FakeProvider
from miyagi.llm.provider import ProviderError


def test_fake_answers_in_order_and_records_calls() -> None:
    """Canned answers come back in order; each call is recorded."""
    fake = FakeProvider([{"n": 1}, {"n": 2}])

    first = fake.complete(system="s", messages=[{"role": "user", "content": "a"}], schema={})
    second = fake.complete(system="s", messages=[{"role": "user", "content": "b"}], schema={})

    assert (first, second) == ({"n": 1}, {"n": 2})
    assert [c.messages[-1]["content"] for c in fake.calls] == ["a", "b"]


def test_fake_raises_a_scripted_failure() -> None:
    """An exception in the script is raised."""
    fake = FakeProvider([ProviderError("down")])

    with pytest.raises(ProviderError, match="down"):
        fake.complete(system="s", messages=[], schema={})


def test_fake_with_nothing_left_fails_the_test() -> None:
    """Calling more often than scripted is a bug in the test."""
    with pytest.raises(AssertionError):
        FakeProvider([]).complete(system="s", messages=[], schema={})
