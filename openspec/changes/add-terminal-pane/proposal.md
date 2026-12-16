# Proposal

## Why

After `miyagi start` the user still has to open a terminal and `cd` into the
workspace by hand, every sitting. And to throw a sitting away and begin it
again takes two commands, `abandon` then `start`.

## What Changes

- `miyagi abandon --restart` abandons as today, then runs `start` on the same
  kata. With `--run` it begins a new run, with an empty workspace.
- A terminal integration opens a pane in the workspace. The only one for now
  is **cmux**: when miyagi runs inside cmux (`CMUX_WORKSPACE_ID` is set and
  `cmux` is on the `PATH`) it runs
  `cmux new-pane --direction down --command 'cd <workspace>'`.
- `start` opens the pane at the end, unless `--no-pane` is given. `advance`
  does not: the pane from `start` is still in the same folder.
- `miyagi pane [kata]` opens one on demand, for the active attempt or the
  named kata's workspace.
- Outside a known terminal, nothing is opened and `start` prints as today.
  A failing terminal command prints one line and never fails `start`.

## Capabilities

### New Capabilities

- `terminal-pane`: detecting the terminal, opening a pane in the workspace,
  automatically and on demand, and failing quietly.

### Modified Capabilities

- `practice-sessions`: `abandon --restart`.

## Impact

- A `terminal.py` module (detection and the cmux command), a `pane` CLI
  command, `--no-pane` on `start`, `--restart` on `abandon`.
- AGENTS.md invariant "miyagi never runs the user's work" gains a line: the
  only other program it runs is the terminal integration's own command.
- The web UI is unchanged: it does not open panes.
- User guide: the Start section, the command table, and a short
  "Terminal integration" section.
