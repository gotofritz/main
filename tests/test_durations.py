"""Typing and showing durations."""

import pytest

from miyagi import MiyagiError
from miyagi.durations import format_duration, parse_duration


@pytest.mark.parametrize(
    ("text", "seconds"),
    [
        ("25m", 1500),
        ("1h30m", 5400),
        ("90s", 90),
        ("25", 1500),
        ("2h", 7200),
        ("1h0m5s", 3605),
        (" 10M ", 600),
    ],
)
def test_parse(text: str, seconds: int) -> None:
    """Parse."""
    assert parse_duration(text) == seconds


@pytest.mark.parametrize("text", ["", "m", "1x", "1m1h", "-5", "0", "0m"])
def test_parse_refuses_nonsense(text: str) -> None:
    """Parse refuses nonsense."""
    with pytest.raises(MiyagiError, match="25m"):
        parse_duration(text)


@pytest.mark.parametrize(
    ("seconds", "text"),
    [(0, "0s"), (45, "45s"), (1500, "25m"), (2110, "35m10s"), (5400, "1h30m"), (3605, "1h0m5s")],
)
def test_format(seconds: int, text: str) -> None:
    """Format."""
    assert format_duration(seconds) == text
