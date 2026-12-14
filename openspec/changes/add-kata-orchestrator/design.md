# Design

## Context

miyagi is a fresh Python 3.14 package (`src/miyagi/`, uv, ruff, ty, pytest
with a 95% coverage gate, TDD enforced by a hook), with no runtime
dependencies yet. The user practises in their own editor and shell; miyagi
prepares, times and records. See proposal.md for the why and the five specs
for the behaviour. Two later changes, `add-kata-generation` and
`add-kata-hints`, add LLM work on top of this one.

## Goals / Non-Goals

**Goals:**

- The app and the user's katas live apart: the app is one repo, installed
  once; each instance is a folder (its own git repo) with only data in it.
- Kata definitions are plain text, diffable and reviewable in a PR, editable
  by hand, so LLM-generated katas can be checked like code.
- A CLI quick to type mid-practice and a local web UI, both thin layers over
  the same services.
- Deterministic tests: clock, paths and instance injected.

**Non-Goals:**

- Running katas or tests (later; the log is ready for it).
- LLM generation and hints (the next two changes).
- Per-skillset templates for `new` (wanted later).
- Sync between machines, several users, authentication, polished design.

## Decisions

### Instance layout

```
my-katas/                       the instance, its own git repo
  katas/<skillset>/<kata>/      definitions, checked in
    kata.toml                   id, title, description, language, test_command
    steps/01-parse/PROMPT.md    + starter files + tests
    steps/01-parse/.reference/  hidden reference implementation
  work/<skillset>/<kata>/       workspace, gitignored, reseeded per run
  .miyagi/miyagi.db             practice history (SQLite), checked in
```

Why split definitions from the workspace: practising in the definition folder
would either commit the user's solutions or leave last time's answer in place
for the next run. Why files for definitions and SQLite for history: the user
wants definitions reviewable (especially generated ones), and history is
queried, edited and summarised, which a state file does badly.

Checking in `miyagi.db` is fine for one user on one machine; its diffs are
not readable. If that bites, an export to text can be added; the database
stays the source of truth for history.

Alternative: everything in SQLite (definitions too). Rejected: generated
katas could not be reviewed as diffs, and hand edits would need a UI.

### Identity

`kata.toml` holds a UUID `id` written by `new`. History rows refer to it, so
moving a folder by hand keeps history. The database keeps a `kata` table
(id, last address, last title, deleted_at) refreshed whenever the instance is
read, so the history of a deleted kata can still be shown by name. Steps are
identified within a run by position and slug, recorded on each attempt.

### Runs, attempts, segments

```sql
kata(id TEXT PK, address TEXT, title TEXT, seen_at TEXT, deleted_at TEXT NULL)
run(id INTEGER PK, kata_id TEXT REFERENCES kata,
    started_at TEXT, finished_at TEXT NULL, step_count INTEGER,
    manual INTEGER NOT NULL DEFAULT 0)          -- log add: one result, no steps
attempt(id INTEGER PK, run_id INTEGER REFERENCES run ON DELETE CASCADE,
        step_index INTEGER, step_slug TEXT,
        state TEXT CHECK (state IN ('active','parked','done')),
        timebox_s INTEGER NULL, duration_s INTEGER NULL,
        outcome TEXT NULL CHECK (outcome IN ('easy','normal','hard','wrong')),
        reported_by TEXT NULL CHECK (reported_by IN ('user')),
        revealed INTEGER NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '')
segment(id INTEGER PK, attempt_id INTEGER REFERENCES attempt ON DELETE CASCADE,
        started_at TEXT, ended_at TEXT NULL)
```

- Partial unique indexes: one `active` attempt overall; one unfinished run
  per kata.
- Running = active with an open segment; paused = active without one. Pause
  and park close the segment; resume and continue open one.
- A run's outcome and duration are derived (worst step, sum of steps), never
  stored, so corrections need no bookkeeping.
- Times are UTC ISO 8601 text to the second. Migrations: an append-only list,
  `PRAGMA user_version` is the index.
- A run keeps its `step_count` from when it started; if the definition gains
  or loses steps meanwhile, the run finishes at the steps it began with.

### Schedule: Leitner boxes from the log

Five boxes (1, 3, 7, 14, 30 days); per completed run, `wrong` to box 1, `hard`
stays, `normal` up one, `easy` up two. The box is a fold over a kata's runs in
time order, never stored. Alternative: SM-2 (Anki) adapts better but needs a
stored ease per kata and gains little with four coarse outcomes. Leitner can
be swapped because nothing is stored.

A long kata is split by its author into steps, or by the user into
timeboxed sittings; both leave a run in progress, which `next` puts first.

### Timebox is a target, not a cut-off

There is no background process, so the CLI cannot stop the clock when a
timebox ends. The attempt keeps running, `status` shows the overrun, the web
page shows a notice, and the user parks or finishes. Durations stay honest.

### Interfaces

CLI: `argparse` subcommands (`init`, `new`, `step`, `check`, `list`, `show`,
`mv`, `rm`, `start`, `pause`, `resume`, `park`, `done`, `abandon`, `status`,
`reveal`, `log`, `stats`, `next`, `serve`). No dependency.

Web: Starlette with Jinja2 templates and htmx (vendored, works offline),
served by uvicorn; Markdown rendered with `markdown-it-py`. Server-rendered
HTML, no JSON API, no build step. Bound to `127.0.0.1`, no login, no CSRF
protection, accepted for one trusted user. Tested with Starlette's
`TestClient` (`httpx` dev dependency). Alternatives: Django (familiar, but its
ORM and migrations duplicate the store); FastAPI (geared to JSON);
`http.server` (no deps, but routing and templates by hand).

### Layers

```
cli.py        parse, call a service, print, exit codes
web/          Starlette app, templates, static; calls services
services/     catalogue, sessions, log, schedule
instance.py   finding the instance, reading and writing kata.toml and steps
store.py      SQLite, migrations, queries
clock.py      Clock protocol; SystemClock, FixedClock
```

## Risks / Trade-offs

- [A hand-edited definition is broken] → `check` names the file; other
  commands skip that kata with a warning.
- [Forgotten running attempt inflates a duration] → `status`, the web
  notice, and correcting the duration in the log.
- [`miyagi.db` merge conflicts if two machines commit] → one user on one
  machine is the assumption; noted, not solved.
- [The local server can be called by any local process] → accepted; bound to
  loopback only.
- [Reveal is honour-based: the reference is a file in the instance] →
  accepted; the user is trusted, the goal is to avoid accidental spoilers.

## Migration Plan

None: no existing data.

## Open Questions

- Per-skillset templates for `new`: wanted later, additive.
- Tuning the box intervals or making them a setting: additive.
- An `open` setting so `start` opens the workspace in an editor: additive.
