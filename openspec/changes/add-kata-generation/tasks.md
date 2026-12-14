# Tasks

## 1. Providers

- [ ] 1.1 Add `llm/settings.py` reading `.miyagi/settings.toml` per job, and `llm/fake.py`; verify the "Provider per job" scenarios in `tests/llm/test_settings.py`
- [ ] 1.2 Add `OpenAICompatibleProvider` over `httpx` with timeouts and error mapping; verify with a stub HTTP transport in `tests/llm/test_openai_compat.py`, covering the "Failures are reported, never fatal" scenarios
- [ ] 1.3 `uv add anthropic` and add `AnthropicProvider` with key lookup from the environment; verify the "Credentials stay out of the instance" scenarios with the SDK's HTTP layer stubbed
- [ ] 1.4 Add `miyagi llm check`; verify the "Provider check" scenario through `tests/test_cli.py` and document provider setup (including `mlx_lm.server`) in `README.md`

## 2. Sources

- [ ] 2.1 Add the `Source` protocol with file and stdin sources and the size limit; verify in `tests/sources/test_text.py`
- [ ] 2.2 `uv add trafilatura` and add the web page source; verify with saved HTML fixtures in `tests/sources/test_web.py`, and that unsupported sources are refused

## 3. Generation

- [ ] 3.1 Add the answer schema, validation and writing through a temporary folder plus `check`; verify valid and invalid answers (saved to `.miyagi/failed/`) with the FakeProvider in `tests/services/test_generate.py`
- [ ] 3.2 Add the versioned generation prompt, example selection (skillset, language, built-in fallback) and one retry on invalid output; verify the "Generate a draft kata" and "Reference katas" scenarios
- [ ] 3.3 Add drafts: `draft` in `kata.toml`, excluded from start, schedule and `next`, listed separately, and `miyagi accept`; verify the "Drafts stay out of practice" scenarios
- [ ] 3.4 Add `miyagi translate` with its prompt; verify the "Translate a kata" scenario
- [ ] 3.5 Wire `generate`, `accept`, `example` and `translate` into the CLI; verify through `tests/test_cli.py` and document them in `README.md`

## 4. Verify

- [ ] 4.1 Add `miyagi verify` building per-step scratch folders and running the test command with a timeout; verify the "Verify references" scenarios with tiny katas whose test command is a shell one-liner, and document it in `README.md`

## 5. Integration

- [ ] 5.1 Run generate (FakeProvider) → check → verify → accept → next in a temporary instance in `tests/test_end_to_end.py`; verify `make qa` passes
