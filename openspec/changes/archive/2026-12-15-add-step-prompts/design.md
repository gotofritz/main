# Design

## Context

Today a step is a folder with one `PROMPT.md`, and an attempt is one step:
started, timed, parked, revealed and graded as a unit (`attempt.step_index`,
`step_slug`; `run.step_count` fixed when the run starts). The workspace
builds up as steps start, by copying each step's files over the user's.
See proposal.md for why the unit is wrong.

## Goals / Non-Goals

**Goals:**

- A step is a sitting of ordered prompts; most katas are a single step.
- Existing katas, attempts and logs keep working unchanged: a step with a
  `PROMPT.md` is a step with one prompt.
- Moving to the next prompt is one command and never touches the clock.
- Stopping mid-step is the existing `park`, now remembering the prompt.

**Non-Goals:**

- Timing or grading each prompt: the step stays the unit of time and outcome.
- CLI commands to add, move or remove prompts (`miyagi step` stays for
  steps); prompt folders are edited by hand for now.
- Running the tests for the user: miyagi still never runs the user's work.
- Revising generation, verify and hints: done in `add-kata-generation` and
  `add-kata-hints` afterwards.

## Decisions

### Prompts as folders under the step

```
steps/01-threads/
  fakenet.py                 starter for the whole step (optional)
  prompts/01-pool/
    PROMPT.md
    test_pool.py
    .reference/downloads.py  the code as it stands after this prompt
  prompts/02-thread-local/
    PROMPT.md
    test_thread_local.py
    .reference/downloads.py
```

A prompt has exactly what a step has today, so the per-prompt rules
(starters and tests copied over the user's files, a hidden reference) are the
existing ones moved down a level. A step with `PROMPT.md` and no `prompts/`
is read as one prompt whose folder is the step folder. Both together is a
`check` problem, so there is never a question of which wins.

Alternative: numbered sections in one `PROMPT.md`. Rejected: tests and
references per prompt would need their own naming scheme, and editing one
long file by hand is worse than folders.

### The attempt remembers its prompt

A new migration adds `attempt.prompt_index` (default 1) and
`attempt.prompt_count` (default 1), so every existing attempt reads as one
prompt reached of one. `prompt_count` is fixed when the attempt starts, the
way `run.step_count` is fixed when the run starts; if prompts are removed by
hand while an attempt is parked, `start` and `advance` refuse with the same
kind of message as a missing step does today.

### `miyagi advance`

Copies the next prompt's files, bumps `prompt_index`, prints the prompt. It
does not touch segments, so the clock is unaffected. `next` was taken (what
to practise next); `advance` reads as moving on within the sitting.

### `done` at any prompt

Ending a step early is a legitimate outcome of a timeboxed sitting, so `done`
is not limited to the last prompt; the reached prompt is logged (`3/5
prompts`) next to the outcome. Ad-hoc stopping points within a big step are
`park`, as today.

## Risks / Trade-offs

- [Two layouts for a step] → the single-`PROMPT.md` form is kept on purpose
  for small katas and old ones; `check` refuses a mix.
- [`prompt_count` fixed at start may go stale after a hand edit] → same
  trade-off as `run.step_count`, with the same refusal.
- [PR 6 (generation) is built on the old shape] → it stays open and is
  revised after this change lands.

## Migration Plan

One append-only migration with defaults; no data rewrite. No kata files
change.

## Open Questions

- Whether prompts deserve CLI management (`miyagi prompt add|mv|rm`):
  additive, later, if editing folders by hand gets tedious.
