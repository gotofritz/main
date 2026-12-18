# Proposal

## Why

Generating whole katas from a source, the plan of `add-kata-generation`, does
not work: local and cloud models alike produce katas that are off, each in
its own way, and fixing one takes an hour of back and forth that has to be
repeated for the next. A meaningful kata needs its author.

What the author does not need to do by hand is the busywork around a
solution they have written: tests that pin it down, and a prompt that reads
well. That is small, checkable work an LLM does reliably, because the author's
own solution is the ground truth and `source-verify` can check the result.

This change replaces `add-kata-generation`. Builds on `add-step-prompts`
(steps made of prompts); `add-kata-hints` reuses the providers introduced
here.

## What Changes

- **Prompt scaffolding**: `miyagi prompt add` makes a prompt folder in a step
  with a placeholder `PROMPT.md` (a heading and a bullet list to fill in), a
  placeholder implementation file and a placeholder reference solution.
- **Steps are always prompt folders**: a step no longer holds a `PROMPT.md`
  of its own. `miyagi new` and `step add` make a step with an empty
  `prompts/` (kept in git by a `.gitkeep`); prompts go in `prompts/NN-<slug>/`.
- **Loose names**: names given when creating or moving are slugified.
- **The author's part**: write the real reference solution and a rough
  `PROMPT.md` of bullet points, by hand, in their own editor.
- **Completion**: `miyagi prompt complete` sends the rough prompt, the
  reference solution and the kata's context to an LLM, which returns tests, a
  polished `PROMPT.md`, and an implementation file derived from the reference:
  the same functions and signatures with empty bodies and comments saying what
  each should do. miyagi writes them, keeps the rough notes, and verifies the
  prompt: the tests must pass with the reference and fail with the stubs.
- **Verify**: `miyagi source-verify <kata>` runs every prompt's tests against its
  reference, as in `add-kata-generation`.
- **LLM providers**: as in `add-kata-generation`, a provider per job
  (`complete`, `hint`): Anthropic's API or any OpenAI-compatible endpoint
  (local MLX, Ollama and others). Keys come from the environment only.
- **Dropped from `add-kata-generation`**: sources (files, web pages),
  `generate`, `translate`, drafts and reference katas.

## Capabilities

### New Capabilities

- `prompt-scaffolding`: adding placeholder prompts, completing a prompt with
  tests and a polished text, and verifying a kata's references against its
  tests.
- `llm-providers`: configuring providers per job, credentials, and how an
  unavailable or failing provider is reported.

### Modified Capabilities

None. `prompt add` writes prompt folders in the format `kata-catalogue`
already defines.

## Impact

- A `services/scaffold.py` and `services/verify.py`, an `llm/` package, CLI
  commands `prompt add`, `prompt complete`, `source-verify` and `llm check`.
- One new runtime dependency, `anthropic`. No `trafilatura`, no web fetching.
- Network calls only from `prompt complete`, `hint` and `llm check`, never
  from practice commands.
- `add-kata-generation` is removed from `openspec/changes/`; PR 6, which
  implements it, is reworked to this change: its providers and `source-verify` stay,
  the rest goes.
