# Proposal

## Why

After `miyagi start` the user still has to open a terminal and `cd` into the
workspace by hand, every sitting. And to throw a sitting away and begin it
again takes two commands, `abandon` then `start`.

## What Changes

- `miyagi abandon --restart` abandons as today, then runs `start` on the same
  kata. With `--run` it begins a new run, with an empty workspace.
- `start` asks the terminal (`add-cmux-integration`) to open a pane in the
  workspace. In cmux that is a new pane below; anywhere else, nothing.
- `start` opens the pane at the end, unless `--no-pane` is given. `advance`
  does not: the pane from `start` is still in the same folder.
- `miyagi pane [kata]` opens one on demand, for the active attempt or the
  named kata's workspace.
- A pane that cannot be opened prints one line and never fails `start`.

Builds on `add-cmux-integration`, which must be built first.

## Capabilities

### New Capabilities

- `terminal-pane`: opening a pane in the workspace, automatically on `start`
  and on demand.

### Modified Capabilities

- `practice-sessions`: `abandon --restart`.

## Impact

- A `pane` CLI command, `--no-pane` on `start`, `--restart` on `abandon`.
- The web UI is unchanged: it does not open panes.
- User guide: the Start section, the command table, and a short
  "Terminal integration" section.
