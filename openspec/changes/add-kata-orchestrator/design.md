# Design

## Context

miyagi is a fresh Python 3.14 package (`src/miyagi/`, uv, ruff, ty, pytest
with a 95% coverage gate, TDD enforced by a hook). It has no runtime
dependencies and no code yet. The user practises katas in their own editor
and shell; miyagi only records. See proposal.md for the why, and the three
specs for the behaviour.

## Goals / Non-Goals

**Goals:**

- A CLI that is quick to type mid-practice (`miyagi start`, `pause`, `done
  hard`) and a local web UI for browsing, both thin layers over the same
  services, so neither holds a rule of its own.
- State that is safe to keep for years: one SQLite file, schema migrations,
  no data in kata folders.
- Deterministic tests: clock and paths injected, in-memory or temporary
  databases.

**Non-Goals:**

- Running katas or their tests (a later change; see "Room for verification").
- Kata templates per skillset (a good later idea), tags.
- A polished web design, accessibility work beyond plain semantic HTML, or
  protecting the web UI against other users or hostile pages.
- Syncing between machines, multiple users, authentication.

## Decisions

### Interfaces: CLI and local web UI

A `miyagi` console script with subcommands (`new`, `list`, `show`, `edit`,
`mv`, `rm`, `start`, `pause`, `resume`, `done`, `abandon`, `status`, `log`,
`stats`, `next`, `serve`). `serve` runs the web UI. The terminal is where the
katas are practised, so the timer commands must be quick to type; the web UI
is for browsing the tree, the history and what is due.

Alternative: a TUI (Textual). For one local user with no security or design
demands a web page costs about the same, and is easier to look at side by
side with an editor.

### Web stack: Starlette, Jinja2 templates, htmx, uvicorn

Server-rendered HTML with small htmx swaps (pause, resume, finish), no
JavaScript build and no JSON API. htmx is a vendored file, so the UI works
offline. Tests drive the app through Starlette's `TestClient` (adds `httpx`
as a dev dependency). The server binds to `127.0.0.1` only; there is no login
and no CSRF protection, accepted for a single trusted user on their own
machine.

Alternatives: Django (familiar from other projects, but its ORM, settings and
migrations duplicate what the SQLite store already does); FastAPI (geared to
JSON APIs); the standard library's `http.server` (no new dependencies, but
routing and templating by hand).

### Argument parsing: standard library `argparse`

Zero runtime dependencies, per the repo's "avoid unnecessary dependencies".
Alternative: Typer or Cyclopts give help text and completion for free; worth
switching if the command surface grows.

### Layers

```
cli.py         parse arguments, call a service, print; exit codes
web/           Starlette app, routes, templates, static htmx; calls services
services/      catalogue, sessions, log, schedule: the rules in the specs
store.py       SQLite connection, migrations, queries
paths.py       root resolution, kata folders, name validation
clock.py       Clock protocol; SystemClock and a FixedClock for tests
```

Services take a `Store`, a `Clock` and the root path through their
constructors; nothing reads the clock or the environment directly.

### Storage: SQLite at `<root>/.miyagi/miyagi.db`

Next to the katas, so moving or backing up the root takes the history with it.
WAL mode, foreign keys on, one transaction per command.

```sql
kata(id INTEGER PK, skillset TEXT, name TEXT, title TEXT,
     description TEXT, created_at TEXT, updated_at TEXT,
     deleted_at TEXT NULL)
-- unique (skillset, name) among live katas only:
-- CREATE UNIQUE INDEX ... ON kata(skillset, name) WHERE deleted_at IS NULL
attempt(id INTEGER PK, kata_id INTEGER REFERENCES kata ON DELETE CASCADE,
        started_at TEXT, finished_at TEXT NULL,
        duration_s INTEGER NULL, outcome TEXT NULL
          CHECK (outcome IN ('easy','normal','hard','wrong')),
        reported_by TEXT NULL CHECK (reported_by IN ('user')),
        note TEXT NOT NULL DEFAULT '')
segment(id INTEGER PK, attempt_id INTEGER REFERENCES attempt ON DELETE CASCADE,
        started_at TEXT, ended_at TEXT NULL)
```

- An attempt with `finished_at IS NULL` is open; a partial unique index
  (`ON attempt((1)) WHERE finished_at IS NULL`) enforces at most one.
- Running = it has a segment with `ended_at IS NULL`; paused = it has none.
  Pause closes the segment, resume opens a new one. No separate status column
  to drift.
- `duration_s` is the sum of segments, written once at finish, so a log entry
  added after the fact (no segments) and an edited duration are stored the
  same way.
- Abandon deletes the attempt (segments cascade).
- Times are UTC ISO 8601 text to the second; converted to local time only for
  display.
- Migrations: an append-only list of SQL scripts, `PRAGMA user_version` is the
  index of the last one applied, run on every open.

### Kata identity is the database row, not the path

`mv` updates `skillset`/`name` and renames the folder in one step, so the
history follows. The folder is renamed first; if the database update fails
the rename is undone.

### Delete removes files, keeps history

`rm` sets `kata.deleted_at` and deletes the folder after one confirmation
(skipped by `--yes`; `--keep-files` leaves the folder). Attempts are never
deleted with their kata, so the history outlives it and still names its last
address. A new kata at the same address is a new row with no history.

### Schedule: Leitner boxes derived from the log

Five boxes (1, 3, 7, 14, 30 days); `wrong` to box 1, `hard` stays, `normal`
up one, `easy` up two. The box is never stored: it is a fold over the kata's
entries in time order, so editing or deleting an entry, or adding one after
the fact, needs no bookkeeping. Cost is linear in a kata's entries, which stay
in the tens. Due date = day of latest entry + interval, compared in local
days.

Alternative: SM-2 (Anki's ease factor) adapts better but needs a stored,
evolving ease per kata and is harder to reason about with four coarse
outcomes. Leitner can be swapped later because nothing is stored.

### Room for verification

`attempt.reported_by` is `user` today. A later change can add `tests` to the
check constraint (a migration), record the test command's result alongside,
and let `done` run a per-kata command instead of taking an outcome from the
user. Nothing in this change assumes the user is the only reporter.

### Duration input

`--duration` accepts `25m`, `1h30m`, `90s` or a bare number of minutes.

## Risks / Trade-offs

- [A folder renamed or deleted outside miyagi drifts from the database] →
  `list` reports untracked and missing katas; adopting is `new` on the same
  address. No automatic repair.
- [Forgetting to finish an attempt inflates its duration] → `status` shows it,
  and `log edit --duration` fixes it after finishing.
- [One open attempt across all katas is restrictive] → matches one person at
  one keyboard and keeps `pause`/`done` argument-free; can be relaxed later
  by letting those commands take a kata.
- [`rm` deletes artefacts] → confirmation by default; the user's own VCS or
  backups are the safety net. The history is kept regardless.
- [The web UI and CLI change the same database at once] → one transaction
  per action and SQLite's locking; a page shows what was true when it loaded.
- [Any local process or web page can call the local server] → accepted for a
  single trusted user; binding to `127.0.0.1` keeps other machines out.

## Migration Plan

None: there is no existing data. The first migration creates the schema.

## Open Questions

- Per-skillset template folders (say `<root>/<skillset>/.template/`) copied
  by `new`: wanted later, additive.
- Tuning the box intervals, or making them a setting: additive.
- Should `start` also open the kata folder (a configured command such as
  `code {path}`)? Additive later.
