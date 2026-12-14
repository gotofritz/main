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
  hard`), with every behaviour reachable from a library layer so a TUI or a
  local web UI can be added later without touching storage or rules.
- State that is safe to keep for years: one SQLite file, schema migrations,
  no data in kata folders.
- Deterministic tests: clock and paths injected, in-memory or temporary
  databases.

**Non-Goals:**

- Running katas or their tests (a later change; see "Room for verification").
- Kata templates per skillset, tags, scheduling or spaced-repetition
  suggestions.
- Syncing between machines, multiple users, authentication.

## Decisions

### Interface: CLI first

A `miyagi` console script with subcommands (`new`, `list`, `show`, `edit`,
`mv`, `rm`, `start`, `pause`, `resume`, `done`, `abandon`, `status`, `log`,
`stats`). The user already lives in a terminal for the katas themselves, and a
CLI is the cheapest interface to test end to end.

Alternatives: a TUI (Textual) is nicer for browsing the tree but adds a
dependency and a harder-to-test layer; a local web UI adds a server for a
single user. Both stay possible because the CLI is a thin layer.

### Argument parsing: standard library `argparse`

Zero runtime dependencies, per the repo's "avoid unnecessary dependencies".
Alternative: Typer or Cyclopts give help text and completion for free; worth
switching if the command surface grows.

### Layers

```
cli.py         parse arguments, call a service, print; exit codes
services/      catalogue, sessions, log: the rules in the specs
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
     UNIQUE(skillset, name))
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

### Delete removes files by default

The user asked to trust them, so `rm` deletes the folder after a single
confirmation (skipped by `--yes`), and `--keep-files` exists for the other
case.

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
  backups are the safety net.

## Migration Plan

None: there is no existing data. The first migration creates the schema.

## Open Questions

- Should `new` copy a per-skillset template folder (say
  `<root>/<skillset>/.template/`) instead of only a README? Additive later.
- Should `start` also open the kata folder (a configured command such as
  `code {path}`)? Additive later.
