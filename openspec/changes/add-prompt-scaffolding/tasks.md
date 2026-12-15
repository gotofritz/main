# Tasks

## 1. Carry over from PR 6

- [ ] 1.1 Rework the `feature-kata-generation` branch: keep `llm/`, `verify`, `llm check` and the placeholder settings; remove `sources/`, `services/generate.py`, its prompts, drafts, the `example` flag and `trafilatura`; rename the `generate` job to `complete`; verify the "llm-providers" scenarios and "Verify references" still pass

## 2. Prompt scaffolding

- [ ] 2.1 `services/scaffold.py`: `add_prompt` with placeholder prompt, implementation and reference per language, `--at`, and converting a single-`PROMPT.md` step; verify the "Add a prompt" scenarios
- [ ] 2.2 Resolve `<kata>` and `<step>` from the current directory inside a step folder; verify "From inside the step"
- [ ] 2.3 `complete_prompt`: refuse placeholders, gather context, call the `complete` provider with `complete-v1.md` and the answer schema, validate paths, keep `.reference/NOTES.md`, write files; drop stubs for files the practiser already has; verify the "Complete a prompt" and "Implementation files" scenarios with the fake provider
- [ ] 2.4 Check with the reference and with the stubs, warn on vacuous tests, one retry on failing tests; verify the "Completed prompts are checked" scenarios

## 3. CLI and docs

- [ ] 3.1 `miyagi prompt add` and `miyagi prompt complete`; tests in `tests/test_cli.py`
- [ ] 3.2 README: the authoring flow (add, write, complete, verify) and what is sent to the provider; AGENTS.md: LLM calls only from `prompt complete`, `hint` and `llm check`; no `sources/`
- [ ] 3.3 Extend `tests/test_end_to_end.py`: new kata, prompt add twice, write references and notes, complete with the fake provider, verify, start and advance; `make qa` passes
