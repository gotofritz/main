"""What every provider shares: reading the model's JSON answer."""

import pytest

from miyagi.llm.provider import UnusableAnswerError, parse_json


def test_parse_json_reads_an_object() -> None:
    """A JSON object is returned as a dict."""
    assert parse_json('{"ok": true}') == {"ok": True}


def test_parse_json_strips_a_code_fence() -> None:
    """Local models often wrap JSON in a fence."""
    assert parse_json('```json\n{"ok": true}\n```\n') == {"ok": True}


@pytest.mark.parametrize("text", ["not json", "[1, 2]", ""])
def test_parse_json_refuses_anything_else_keeping_the_text(text: str) -> None:
    """Text that is not a JSON object is unusable, and kept for inspection."""
    with pytest.raises(UnusableAnswerError) as caught:
        parse_json(text)

    assert caught.value.raw == text
