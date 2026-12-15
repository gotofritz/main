# Tasks

## 1. Kata format

- [ ] 1.1 Read prompt folders in `instance.py`: a `Prompt` (index, slug, path) per `prompts/NN-<slug>/`, or one prompt for a step with `PROMPT.md`; step-level starter files; problems for both forms together, an empty `prompts/`, a prompt without `PROMPT.md` and bad prompt names; verify the "Step contents" and "Names" scenarios in `tests/test_instance.py`
- [ ] 1.2 `show` (CLI) and the kata page list each step's prompts and their files, never the reference; verify the "List and show katas" scenarios

## 2. Practice

- [ ] 2.1 Add a migration with `attempt.prompt_index` and `attempt.prompt_count` (defaults 1); verify old attempts read as prompt 1 of 1 in `tests/test_store.py`
- [ ] 2.2 `start` copies step-level starters then the current prompt's files, prints that prompt, and a parked attempt resumes at its prompt; verify the "Start or continue", "Workspace" and "Timebox and park" scenarios in `tests/services/test_sessions.py`
- [ ] 2.3 Add `sessions.advance` and `miyagi advance`, leaving the clock alone; verify the "Advance through prompts" scenarios
- [ ] 2.4 `reveal` shows the current prompt's reference; `done` records the prompt reached; status shows `prompt i/m`; verify the "Reference implementations stay hidden", "Finish a step" and "Status" scenarios

## 3. Log and web

- [ ] 3.1 `miyagi log` shows `i/m prompts` on step results that stopped early; verify the "Log contents" scenarios in `tests/services/test_log.py`
- [ ] 3.2 The attempt page renders the current prompt with `prompt i/m` and an Advance button; the status banner shows the prompt; verify the "Pages" scenarios in `tests/web/`

## 4. Docs and integration

- [ ] 4.1 README: the kata format with prompts, sizing (a kata is about 20–30 minutes; split bigger ones into steps), `advance`; update the Architecture section of AGENTS.md if anything there changes
- [ ] 4.2 Extend `tests/test_end_to_end.py` with a one-step kata of three prompts: start, advance, park, start (same prompt), advance, done; verify `make qa` passes
