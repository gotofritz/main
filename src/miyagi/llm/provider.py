"""What every provider offers, and how a provider fails.

A provider answers with JSON matching a schema. Every failure is a
`ProviderError`, a one-line reason the CLI and the web UI show as is.
"""

import json
import re
from collections.abc import Mapping
from typing import Protocol

from miyagi import MiyagiError

# `{"role": "user" | "assistant", "content": ...}`.
Message = dict[str, str]
Schema = Mapping[str, object]

FENCE = re.compile(r"\A\s*```[a-z]*\n(.*)\n```\s*\Z", re.DOTALL)


class ProviderError(MiyagiError):
    """The provider is unreachable, too slow, refused the request or answered unusably."""


class UnusableAnswerError(ProviderError):
    """An answer that is not what was asked for; `raw` keeps it for inspection."""

    def __init__(self, message: str, *, raw: str) -> None:
        super().__init__(message)
        self.raw = raw


class Provider(Protocol):
    """A language model behind some API."""

    model: str
    label: str
    """How the user knows it: `anthropic claude-opus-5-5`."""

    def complete(
        self, *, system: str, messages: list[Message], schema: Schema
    ) -> dict[str, object]:
        """The model's answer, a JSON object meant to match `schema`."""
        ...


def parse_json(text: str) -> dict[str, object]:
    """The JSON object in `text`, which may sit in a Markdown code fence."""
    fenced = FENCE.match(text)
    try:
        answer = json.loads(fenced[1] if fenced else text)
    except json.JSONDecodeError as error:
        raise UnusableAnswerError(f"the answer is not JSON: {error}", raw=text) from None
    if not isinstance(answer, dict):
        raise UnusableAnswerError("the answer is not a JSON object", raw=text)
    return answer


def request_summary(label: str, *, system: str, messages: list[Message], schema: Schema) -> str:
    """One line for `--verbose`: who is asked for what, and how big the request is."""
    asked = schema.get("required", "an answer")
    size = len(system) + sum(len(m["content"]) for m in messages)
    count = f"{len(messages)} message{'s' if len(messages) != 1 else ''}"
    return f"-> {label}: asking for {asked}, {count}, {size} characters"
