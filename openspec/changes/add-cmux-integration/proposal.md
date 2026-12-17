# Proposal

## Why

The user practises in cmux. miyagi could open a pane in the workspace, show
the running kata in cmux's sidebar and notify when a timebox is up, but
nothing in it knows about the terminal it runs in. Before any command uses
cmux, the knowledge of cmux needs one home that the rest of the app can call
without caring which terminal it is in.

## What Changes

- A `Terminal` strategy with the cmux actions miyagi has a use for:
  `open_pane(folder, direction)`, `send(text)`, `notify(title, body)`,
  `set_status(text)` and `clear_status()`.
- Two implementations: `Cmux`, which runs the `cmux` CLI, and `Plain`, which
  does nothing. `detect()` returns `Cmux` when `CMUX_WORKSPACE_ID` is set,
  `Plain` otherwise; `MIYAGI_TERMINAL=none` forces `Plain`.
- A failing `cmux` command never raises: it returns a one-line reason the
  caller can print.
- No command uses it yet. `add-terminal-pane` (abandon `--restart`, a pane
  on `start`, `miyagi pane`) builds on it.

## Capabilities

### New Capabilities

- `terminal-integration`: detecting the terminal, the actions a terminal
  offers, and failing without breaking the caller.

### Modified Capabilities

None.

## Impact

- `src/miyagi/terminal.py` and its tests. No dependency, no settings.
- AGENTS.md: `terminal.py` in the layers, and the invariant "miyagi never
  runs the user's work" notes that the terminal integration's own commands
  are the other program it runs.
