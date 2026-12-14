# Proposal

## Why

Writing good multi-step katas by hand is slow, and the material worth
practising is already out there: blog articles, library documentation, notes,
talks. An LLM can turn that material into a kata in the instance's own format
(steps with a prompt, tests and a reference implementation), as offline work
the user then reviews like any other change to their instance.

Builds on `add-kata-orchestrator` (kata format, instances). `add-kata-hints`
reuses the providers introduced here.

## What Changes

- **LLM providers**: a provider is chosen per job (`generate`, `hint`) in the
  instance's settings: Anthropic's API, or any OpenAI-compatible endpoint,
  which covers local MLX (`mlx_lm.server`), Ollama and others. API keys come
  from the environment, never from the instance.
- **Sources**: `miyagi generate --from <source> --into <address>` reads free text (a file or
  stdin) or a web page (article or documentation) and turns it into plain
  text. Sources are pluggable; video transcripts and others come later, one
  at a time.
- **Generation**: the provider gets the source text, the target skillset and
  language, and the instance's reference katas as examples, and returns a
  kata broken into steps, each with a prompt, tests and a reference
  implementation. It is written as a **draft** kata.
- **Drafts**: kept out of the schedule and `next` until the user accepts
  them; listed separately; checked like any kata.
- **Verify**: `miyagi verify <kata>` runs each step's tests against its
  reference implementation in a scratch folder, to catch broken generated
  katas before they are practised. The user asks for it; it never runs
  the user's own work.
- **Translate**: `miyagi translate <kata> --into <address> --language <lang>`
  asks the provider for a draft of the same kata in another language.
- **Reference katas**: the user marks katas as examples for generation.

## Capabilities

### New Capabilities

- `llm-providers`: configuring providers per job, credentials, and how an
  unavailable or failing provider is reported.
- `kata-generation`: sources, generating and translating draft katas,
  reference katas, drafts, and verifying a kata's references against its
  tests.

### Modified Capabilities

None. The draft state is new behaviour of katas created by this capability;
the catalogue's rules apply to drafts unchanged, and `next` and the schedule
ignore them as described in `kata-generation`.

## Impact

- New `llm/` and `sources/` packages in `src/miyagi/`, new CLI commands.
- New runtime dependencies: `anthropic`, an HTTP client (`httpx`, already a
  dev dependency) and a readable-text extractor for web pages
  (`trafilatura`); justified in design.md.
- Network calls only from `generate`, `translate` and a source fetch, never
  from practice commands.
