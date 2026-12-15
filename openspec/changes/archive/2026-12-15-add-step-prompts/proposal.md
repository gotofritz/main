# Proposal

## Why

A kata is meant to be one sitting of about 20–30 minutes: read a prompt,
code, confirm with the tests, read the next prompt, and so on. The specs
built so far make a step a single prompt, timed and graded on its own, so a
kata of that size became many tiny steps, each a sitting of its own, and
generation aimed at 5–20 minute steps. The unit of practice is wrong, and
everything built on it (generation, hints, verify) inherits the mistake.

This change makes a step a sitting made of an ordered sequence of prompts.
Most katas have a single step; a bigger one is split into steps of 20–30
minutes each. A user who wants to stop in the middle of a step parks it, as
today, and comes back to the same prompt.

`add-kata-generation` (implemented, not merged) and `add-kata-hints` were
written for the old shape; they are revised after this change, not before.

## What Changes

- **Kata format**: a step folder holds either `PROMPT.md` (a step with one
  prompt, as today, so existing katas stay valid) or `prompts/NN-<slug>/`
  folders, each with its `PROMPT.md`, starter files, tests and `.reference/`.
  Files directly in the step folder are starters for the whole step.
- **Practice**: one attempt per step, timed and graded once, as today. Within
  it, `miyagi advance` moves to the next prompt without touching the clock:
  it copies that prompt's files into the workspace and prints the prompt.
  `miyagi done` may be given at any prompt; the attempt records how far it
  got.
- **Park and resume** keep the current prompt; `start` continues there.
- **Reveal** shows the current prompt's reference.
- **Status, log and web UI** show the prompt as well as the step
  (`step 1/1, prompt 3/5`), and the web attempt page gets an Advance button.
- `check` validates prompt folders; `show` lists each step's prompts.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kata-catalogue`: step contents gain an ordered list of prompts; names and
  checks cover prompt folders; `show` lists them.
- `practice-sessions`: an attempt moves through its step's prompts
  (`advance`), resumes at its prompt, reveals the current prompt's reference,
  and records the prompt reached; status shows it.
- `practice-log`: a step result shows how many of its prompts were reached.
- `web-ui`: the attempt page shows the current prompt and can advance.

## Impact

- `instance.py` (reading prompt folders), `services/sessions.py` (advance,
  prompt index on the attempt), a new migration adding the prompt index and
  count to `attempt`, `cli.py`, the web attempt page, README.
- `add-kata-generation` is revised afterwards: its answer schema, prompt and
  `verify` move to steps made of prompts. PR 6 stays open until then.
- Existing katas and history are unaffected: a step with `PROMPT.md` is a
  step with one prompt, and old attempts read as having reached it.
