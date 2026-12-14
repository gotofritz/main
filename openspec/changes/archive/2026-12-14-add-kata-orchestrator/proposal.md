# Proposal

## Why

Practising katas across many skill areas only works if it is easy to see what
exists, what to do next, and how earlier attempts went. Today miyagi is an
empty package and katas live as loose folders. miyagi needs to hold katas,
take the user through them step by step, time and record each attempt, and
bring katas back on a flash-card schedule, while the practice itself happens
in whatever editor, shell or environment the user prefers.

This is the first of three changes. `add-kata-generation` (LLMs turn articles,
docs and text into katas) and `add-kata-hints` (LLM hints during practice)
build on it.

## What Changes

- **Instances**: the app is installed once; `miyagi init` makes an instance,
  a folder meant to be its own git repository, holding kata definitions
  (`katas/`), a gitignored practice workspace (`work/`) and the practice
  database (`.miyagi/miyagi.db`, SQLite).
- **Katas are plain files**: `katas/<skillset>/<kata>/kata.toml` (id, title,
  language, test command) and ordered steps, each with a `PROMPT.md`, starter
  files, tests and a hidden `.reference/` implementation. Made by hand or with
  `miyagi new` and `miyagi step add|mv|rm`; checked with `miyagi check`.
- **Practice runs**: `miyagi start` prepares the workspace for the next step,
  prints its prompt, and times it. Pause and resume; set a timebox and park to
  continue another day; finish each step as `easy`, `normal`, `hard` or
  `wrong`. A run through all steps gets the worst step's outcome.
- **A practice log**: every run and step result is kept, can be added after
  the fact, corrected or deleted, and is summarised per kata and skillset.
  History outlives a deleted kata.
- **Flash-card scheduling**: run outcomes move a kata between five boxes (1,
  3, 7, 14, 30 days); `miyagi next` lists unfinished runs at their next step,
  then what is due, then what was never practised.
- **A local web UI** (`miyagi serve`, 127.0.0.1 only) with the same actions,
  showing prompts rendered.
- miyagi never runs a kata or its tests in this change; an outcome records
  who reported it, so test-verified outcomes can be added later.
- No login, no users: one person, trusted, on their own machine.

## Capabilities

### New Capabilities

- `kata-catalogue`: instances, the kata and step file layout, creating,
  checking, listing, moving and deleting katas and steps, hidden references.
- `practice-sessions`: runs and attempts, the workspace, start, pause,
  resume, timebox, park, finish, abandon, status, durations.
- `practice-log`: the record of runs and step results, adding, correcting and
  deleting them, history and summaries.
- `practice-schedule`: flash-card boxes from the log, due dates, and what to
  practise next.
- `web-ui`: the local web server and its pages, behaving like the CLI.

### Modified Capabilities

None: there are no existing specs.

## Impact

- New code under `src/miyagi/` (instance files, storage, services, CLI, web)
  with tests, and a `miyagi` console script, installed with `uv tool install`.
- Runtime dependencies for the web UI and Markdown rendering (see design.md);
  TOML reading, SQLite and argument parsing come from the standard library.
- `README.md` gains a usage section.
- Writes only inside the instance folder.
