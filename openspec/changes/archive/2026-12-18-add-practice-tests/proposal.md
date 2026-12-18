# Proposal

## Why

While practising, the user runs the `Tests:` command by hand, then
`advance` or `done` whatever the result. miyagi can run the tests itself,
and stop the user moving on with red tests by accident.

## What Changes

- `miyagi test` runs the active prompt's test command in the workspace, with
  its output on the terminal, and exits 0 when the tests pass.
- `advance` and `done` run the tests first and refuse when they fail;
  `--force` moves on anyway. `done wrong` never runs them.
- The web UI's advance and finish follow the same rule (no force there: the
  CLI is the escape hatch).
- **BREAKING**: `check` and `verify` are renamed `source-check` and
  `source-verify`, so they are not mistaken for checks of the user's work.
  (The rename is applied in `add-prompt-scaffolding`'s specs, where both are
  defined.)

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `practice-sessions`: running the tests; advance and finish need them green
  (a new requirement; the existing ones are unchanged).
- `web-ui`: it may run the tests, through advance and finish only.

## Impact

- `sessions.run_tests`, a `TestRunner` on `Ctx` (injected in tests), `--force`
  on `advance` and `done`, a `test` command.
- AGENTS.md: the invariant "miyagi never runs the user's work" now names
  this, its one exception, made on the user's request.
