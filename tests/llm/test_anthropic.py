"""Anthropic's API through the official SDK, with its HTTP layer stubbed."""

import json
from collections.abc import Callable

import httpx2
import pytest

from miyagi.llm.anthropic import AnthropicProvider
from miyagi.llm.provider import ProviderError, UnusableAnswerError

SCHEMA = {"type": "object", "properties": {"ok": {"type": "boolean"}}}
Handler = Callable[[httpx2.Request], httpx2.Response]


def stream(text: str, stop_reason: str = "end_turn") -> httpx2.Response:
    """A streamed message holding one text block."""
    events = [
        (
            "message_start",
            {
                "type": "message_start",
                "message": {
                    "id": "msg_1",
                    "type": "message",
                    "role": "assistant",
                    "model": "claude-opus-5-5",
                    "content": [],
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {"input_tokens": 1, "output_tokens": 0},
                },
            },
        ),
        (
            "content_block_start",
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {"type": "text", "text": ""},
            },
        ),
        (
            "content_block_delta",
            {
                "type": "content_block_delta",
                "index": 0,
                "delta": {"type": "text_delta", "text": text},
            },
        ),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        (
            "message_delta",
            {
                "type": "message_delta",
                "delta": {"stop_reason": stop_reason, "stop_sequence": None},
                "usage": {"output_tokens": 5},
            },
        ),
        ("message_stop", {"type": "message_stop"}),
    ]
    body = "".join(f"event: {name}\ndata: {json.dumps(data)}\n\n" for name, data in events)
    return httpx2.Response(200, text=body, headers={"content-type": "text/event-stream"})


def provider(handler: Handler) -> AnthropicProvider:
    """A provider whose HTTP requests go to `handler`."""
    return AnthropicProvider(
        model="claude-opus-5-5",
        api_key="sk-test",
        timeout_s=120,
        transport=httpx2.MockTransport(handler),
    )


def test_asks_for_structured_output_and_reads_it() -> None:
    """The schema goes in `output_config`; the text answer is parsed."""
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return stream('{"ok": true}')

    result = provider(handler).complete(
        system="be brief", messages=[{"role": "user", "content": "hi"}], schema=SCHEMA
    )

    assert result == {"ok": True}
    body = json.loads(seen[0].content)
    assert "sk-test" in (
        seen[0].headers.get("x-api-key", "") + seen[0].headers.get("authorization", "")
    )
    assert body["model"] == "claude-opus-5-5"
    assert body["system"] == "be brief"
    assert body["output_config"] == {"format": {"type": "json_schema", "schema": SCHEMA}}


def raise_error(error: Exception) -> Handler:
    """A handler that fails the way a network does."""

    def handler(_: httpx2.Request) -> httpx2.Response:
        raise error

    return handler


@pytest.mark.parametrize(
    ("handler", "message"),
    [
        (raise_error(httpx2.ConnectError("refused")), "Anthropic's API is unreachable"),
        (raise_error(httpx2.ReadTimeout("slow")), "timed out after 120 s"),
        (
            lambda _: httpx2.Response(
                401,
                json={
                    "type": "error",
                    "error": {"type": "authentication_error", "message": "invalid x-api-key"},
                },
            ),
            "refused the request: 401",
        ),
    ],
)
def test_failures_are_one_line_reasons(handler: Handler, message: str) -> None:
    """Unreachable, slow and refusing APIs each say so."""
    with pytest.raises(ProviderError, match=message):
        provider(handler).complete(system="s", messages=[], schema=SCHEMA)


def test_a_cut_off_answer_is_unusable() -> None:
    """Running out of tokens leaves an unusable answer, kept for inspection."""
    with pytest.raises(UnusableAnswerError, match="max_tokens") as caught:
        provider(lambda _: stream('{"ok": ', "max_tokens")).complete(
            system="s", messages=[], schema=SCHEMA
        )

    assert caught.value.raw == '{"ok": '
