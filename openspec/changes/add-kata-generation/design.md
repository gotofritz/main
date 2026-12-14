# Design

## Context

Builds on `add-kata-orchestrator`: katas are files in an instance
(`kata.toml`, `steps/NN-slug/` with `PROMPT.md`, tests, `.reference/`), and
`miyagi check` validates them. See proposal.md for the why and the two specs
for the behaviour.

## Goals / Non-Goals

**Goals:**

- Generated katas are ordinary files, reviewed as a diff and verified before
  practice.
- Providers are swappable: cloud for quality, local for privacy or offline.
- Adding a source kind (video transcripts, PDFs, repositories) is one new
  module, not a change to generation.

**Non-Goals:**

- Video, PDF or repository sources (later, one at a time).
- Generating several katas from one source in a single call.
- Running the user's own work against the tests (still later).

## Decisions

### Two provider kinds

`anthropic` through the official SDK (structured output via tool use), and
`openai-compatible` through plain HTTP chat completions with a JSON response
format. The second covers `mlx_lm.server`, Ollama, LM Studio and llama.cpp,
so local MLX needs no MLX code in miyagi. Alternative: a multi-provider
library (LiteLLM); rejected as a large dependency for two kinds.

```
llm/
  provider.py     Provider protocol: complete(job, messages, schema) -> dict
  anthropic.py    AnthropicProvider
  openai_compat.py
  settings.py     reading .miyagi/settings.toml, per-job choice
  fake.py         FakeProvider for tests (canned answers, scripted failures)
```

Settings live in the instance (`.miyagi/settings.toml`, checked in) since the
choice of model is part of how an instance's katas were made; keys never do.

### Structured answer, then files

The provider returns JSON matching a schema: kata title, description, and
steps, each with slug, prompt, a list of files (path, contents, role:
`starter`, `test` or `reference`). miyagi validates it, writes it to a
temporary folder, runs the same checks as `miyagi check`, and only then
moves it into `katas/`. An invalid answer is saved to `.miyagi/failed/` with
a timestamp. One retry with the validation errors fed back before giving up.

### Prompts versioned in code

The generation and translation prompts are files in the package with a
version number; `kata.toml` records `generated_by = {model, prompt_version,
source}` so a kata can be regenerated when a prompt improves.

### Sources as a small protocol

`Source.read(ref) -> SourceText(title, text, origin)`. File and stdin read
text as is. Web pages are fetched with `httpx` and reduced to readable text
with `trafilatura`, which handles articles and most documentation pages.
Alternative: `readability-lxml` (similar, less maintained) or sending raw
HTML to the model (wastes context, worse results). Text over a limit (default
60k characters) is refused with a message rather than silently cut.

### Verify runs in a scratch folder

`verify` builds, per step, a temp folder from starters, tests and references
of steps 1..k (later files overwrite earlier ones, like the workspace), runs
`test_command` with a timeout (default 120 s), and reports. It is an explicit
user command on the user's own instance, so no sandbox beyond the temp
folder: the user is trusted.

### Drafts are a flag in `kata.toml`

`draft = true` keeps the kata in the instance and in git while it is
reviewed. Alternative: a separate `drafts/` folder; rejected because accept
would be a move and history-by-id already handles moves, so a flag is
simpler.

## Risks / Trade-offs

- [Generated tests or references are wrong] → `verify` before `accept`, and
  the diff review.
- [Source text is copyrighted] → the kata is generated for the user's own
  practice; nothing is published by miyagi.
- [Local models produce weaker katas] → choose per job; `failed/` keeps bad
  answers to compare models.
- [Prompts sent to a cloud provider include the source and example katas] →
  the user chooses the provider; documented in the README.

## Migration Plan

None. Existing katas are unaffected; `draft` defaults to false.

## Open Questions

- Which source kind comes next (video transcripts are the user's likely
  pick): one change each, later.
- Whether `generate` should offer to run `verify` and `accept` in one go:
  additive.
