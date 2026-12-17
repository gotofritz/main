# Tasks

## 1. Carry over from PR 6

- [x] 1.1 Rework the `feature-kata-generation` branch: keep `llm/`, `verify`, `llm check` and the placeholder settings; remove `sources/`, `services/generate.py`, its prompts, drafts, the `example` flag and `trafilatura`; rename the `generate` job to `complete`; verify the "llm-providers" scenarios and "Verify references" still pass

## 2. Prompt scaffolding

- [x] 2.1 `services/scaffold.py`: `add_prompt` with placeholder prompt, implementation and reference named after the slug, `--at`; verify the "Add a prompt" scenarios
- [x] 2.2 Resolve `<kata>` and `<step>` from the current directory inside a step folder; verify "From inside the step"
- [x] 2.3 `complete_prompt`: refuse placeholders, gather context, call the `complete` provider with `complete-v1.md` and the answer schema, validate paths, keep `.reference/NOTES.md`, write files; verify the "Complete a prompt" and "Implementation files" scenarios with the fake provider
- [x] 2.4 Check with the reference and with the stubs, warn on vacuous tests, one retry on failing tests; verify the "Completed prompts are checked" scenarios

## 3. CLI and docs

- [x] 3.1 `miyagi prompt add` and `miyagi prompt complete`; tests in `tests/test_cli.py`
- [x] 3.2 README: the authoring flow (add, write, complete, verify) and what is sent to the provider; AGENTS.md: LLM calls only from `prompt complete`, `hint` and `llm check`; no `sources/`
- [x] 3.3 Extend `tests/test_end_to_end.py`: new kata, prompt add twice, write references and notes, complete with the fake provider, verify, start and advance; `make qa` passes

## 4. Authoring feedback

- [x] 4.1 Slugify names given to `new`, `mv`, `step add` and `prompt add`
- [x] 4.2 Steps are always prompt folders: `new` and `step add` make an empty `prompts/` with a `.gitkeep`; a `PROMPT.md` outside `prompts/` is a problem; a step with no prompts is valid but cannot be started
- [x] 4.3 Python reference placeholders start with PEP 723 inline script metadata
- [x] 4.4 Split `prompt complete` into four requests (brief, stubs, tests, PROMPT.md), each with its own system prompt and retry; a failing-tests retry repeats only the tests request
- [x] 4.5 Python stubs built with `ast` (`services/stubs.py`), skipping the stubs request
- [x] 4.6 No retries in `prompt complete`; `--verbose` prints each request and the raw reply
- [x] 4.7 Save each part as it arrives (`.reference/BRIEF.md`); `--brief`, `--stubs`, `--tests`, `--prompt` run only those parts
- [x] 4.8 A Python `pytest` test command runs through uv with the references' PEP 723 dependencies; `start` and `advance` print it
