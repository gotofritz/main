# Design

## Context

See proposal.md for the why and `specs/terminal-pane/spec.md` for the
behaviour. The terminal comes from `terminal.detect()` (`add-cmux-integration`);
this change only decides when to ask it for a pane, and where.

## Goals / Non-Goals

**Goals:**

- Start typing as soon as a sitting starts, with no setup.

**Non-Goals:**

- Closing panes, or reusing a pane between prompts.
- Opening panes from the web UI.

## Decisions

### The workspace, not the definition

The pane opens in `work/<skillset>/<kata>/`, where the user practises, not in
`katas/…/prompts/NN-<slug>/`: practising in the definition would mix the
user's work with the kata's files, and `.reference/` lives there.

### One pane per sitting

`start` opens a pane when it starts or continues an attempt. `advance` does
not, because the workspace is the same folder and the pane from `start` is
still there. `miyagi pane` is there for the times one was closed.

### Failure

A reason returned by the terminal is printed to stderr as
`Could not open a pane: <reason>`; the command that asked still exits 0.

## Risks / Trade-offs

- [A pane on every `start`, even on a continue] → `--no-pane`, and
  `MIYAGI_TERMINAL=none` for good.
