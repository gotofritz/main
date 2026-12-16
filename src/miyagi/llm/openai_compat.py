"""Any OpenAI-compatible chat completions endpoint: mlx_lm.server, Ollama, LM Studio, llama.cpp."""

import time
from collections.abc import Callable

import httpx2

from miyagi.llm.provider import (
    Message,
    ProviderError,
    Schema,
    UnusableAnswerError,
    parse_json,
    request_summary,
)

# Servers default to a few hundred tokens (mlx_lm.server: 512), too few for a test
# file, let alone a thinking model's reasoning before it.
MAX_TOKENS = 32000


class OpenAICompatibleProvider:
    """Plain HTTP to `<base_url>/chat/completions`, asking for a JSON answer."""

    def __init__(
        self,
        *,
        model: str,
        base_url: str,
        api_key: str | None,
        timeout_s: float,
        transport: httpx2.BaseTransport | None = None,
        log: Callable[[str], None] | None = None,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.label = f"openai-compatible {model} at {self.base_url}"
        self.timeout_s = timeout_s
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._client = httpx2.Client(timeout=timeout_s, headers=headers, transport=transport)
        self._log = log or (lambda _: None)

    def complete(
        self, *, system: str, messages: list[Message], schema: Schema
    ) -> dict[str, object]:
        """Ask for an answer matching `schema`; the schema is in the prompt as well."""
        body = {
            "model": self.model,
            "max_tokens": MAX_TOKENS,
            "messages": [{"role": "system", "content": system}, *messages],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "answer", "schema": schema},
            },
        }
        self._log(request_summary(self.label, system=system, messages=messages, schema=schema))
        started = time.monotonic()
        try:
            response = self._client.post(f"{self.base_url}/chat/completions", json=body)
        except httpx2.TimeoutException:
            raise ProviderError(f"{self.label} timed out after {self.timeout_s:g} s") from None
        except httpx2.TransportError:
            raise ProviderError(f"the provider at {self.base_url} is unreachable") from None
        self._log(
            f"<- {response.status_code} after {time.monotonic() - started:.0f} s:\n{response.text}"
        )
        if response.is_error:
            raise ProviderError(
                f"{self.label} refused the request: {response.status_code} {response.text[:200]}"
            )
        try:
            choice = response.json()["choices"][0]
            if choice.get("finish_reason") == "length":
                raise UnusableAnswerError(
                    f"{self.label} ran out of tokens; the answer is cut off", raw=response.text
                )
            content = choice["message"].get("content")
        except ValueError, KeyError, IndexError, TypeError, AttributeError:
            raise UnusableAnswerError(
                f"{self.label} answered with something that is not a chat completion: "
                + " ".join(response.text.split())[:300],
                raw=response.text,
            ) from None
        if not isinstance(content, str) or not content.strip():
            raise UnusableAnswerError(
                f"{self.label} gave no answer text (a thinking model may have spent its "
                "answer on reasoning)",
                raw=response.text,
            )
        return parse_json(content)
