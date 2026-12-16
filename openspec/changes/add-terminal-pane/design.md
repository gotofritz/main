# Design

## Context

See proposal.md for the why and `specs/terminal-pane/spec.md` for the
behaviour. cmux identifies its terminals with `CMUX_WORKSPACE_ID` and
`CMUX_SURFACE_ID`; its CLI only works from a process started inside cmux.

## Goals / Non-Goals

**Goals:**

- No setup: inside cmux it works; anywhere else nothing changes.
- One place that knows about cmux, so a second terminal (tmux, WezTerm) is
  one more function, not a redesign.

**Non-Goals:**

- Other terminals now.
- Closing panes, or reusing a pane between prompts.
- Opening panes from the web UI (the server is not inside the user's
  terminal).

## Decisions

### Detect, don't configure

The integration is chosen from the environment, not `settings.toml`: the
instance is checked in and shared between machines, and which terminal the
user is in is a fact about this machine and this moment. `MIYAGI_TERMINAL=none`
turns it off; `--no-pane` turns it off for one command.

### The workspace, not the definition

The pane opens in `work/<skillset>/<kata>/`, where the user practises, not in
`katas/…/prompts/NN-<slug>/`: practising in the definition would mix the
user's work with the kata's files, and `.reference/` lives there.

### One pane per sitting

`start` opens a pane when it starts or continues an attempt. `advance` does
not, because the workspace is the same folder and the pane from `start` is
still there. `miyagi pane` is there for the times one was closed.

### Quoting

The workspace path is passed through `shlex.quote` inside the `cd` command,
and the `cmux` command is run as an argument list, never through a shell.

### Failure

The command runs with a 5 second timeout. A missing binary, a non-zero exit
or a timeout prints `Could not open a pane: <reason>` to stderr; the command
that asked still exits 0.

## Risks / Trade-offs

- [cmux changes its CLI] → the command lives in one function with a test of
  the argument list; the guide says how to turn it off.
- [A pane on every `start`, even on a continue] → `--no-pane`, and
  `MIYAGI_TERMINAL=none` for good.
