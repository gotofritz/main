"""Anthropic's API through the official SDK, with structured output."""

import time
from collections.abc import Callable

import anthropic
import httpx2

from miyagi.llm.provider import (
    Message,
    ProviderError,
    Schema,
    UnusableAnswerError,
    parse_json,
    request_summary,
)

# Room for a whole kata; streaming keeps long answers clear of HTTP timeouts.
MAX_TOKENS = 64000


class AnthropicProvider:
    """Messages API, streamed, with the answer constrained to the schema."""

    def __init__(
        self,
        *,
        model: str,
        api_key: str,
        timeout_s: float,
        transport: httpx2.BaseTransport | None = None,
        log: Callable[[str], None] | None = None,
    ) -> None:
        self.model = model
        self.label = f"anthropic {model}"
        self.timeout_s = timeout_s
        self._client = anthropic.Anthropic(
            api_key=api_key,
            timeout=timeout_s,
            max_retries=0,
            http_client=anthropic.DefaultHttpxClient(transport=transport) if transport else None,
        )
        self._log = log or (lambda _: None)

    def complete(
        self, *, system: str, messages: list[Message], schema: Schema
    ) -> dict[str, object]:
        """Ask for an answer matching `schema`."""
        self._log(request_summary(self.label, system=system, messages=messages, schema=schema))
        started = time.monotonic()
        try:
            with self._client.messages.stream(
                model=self.model,
                max_tokens=MAX_TOKENS,
                system=system,
                # Plain {"role", "content"} dicts are valid MessageParams; ty cannot see it.
                messages=messages,  # ty: ignore[invalid-argument-type]
                output_config={"format": {"type": "json_schema", "schema": dict(schema)}},
            ) as stream:
                message = stream.get_final_message()
        except anthropic.APITimeoutError:
            raise ProviderError(f"{self.label} timed out after {self.timeout_s:g} s") from None
        except anthropic.APIConnectionError:
            raise ProviderError("Anthropic's API is unreachable") from None
        except anthropic.APIStatusError as error:
            raise ProviderError(
                f"{self.label} refused the request: {error.status_code} {error.message}"
            ) from None
        text = "".join(block.text for block in message.content if block.type == "text")
        self._log(f"<- {message.stop_reason} after {time.monotonic() - started:.0f} s:\n{text}")
        if message.stop_reason in ("max_tokens", "refusal"):
            raise UnusableAnswerError(
                f"{self.label} stopped early: {message.stop_reason}", raw=text
            )
        return parse_json(text)
