# Design

## Context

cmux sets `CMUX_WORKSPACE_ID` (and `CMUX_SURFACE_ID`) in every terminal it
starts, and its CLI only works from a process started inside cmux.

## Goals / Non-Goals

**Goals:**

- One module knows about cmux; callers ask a `Terminal` and never branch on
  which one it is.
- No setup: inside cmux it works, anywhere else every action is a no-op.

**Non-Goals:**

- Other terminals (tmux, WezTerm) now; they would be another class.
- Every cmux command: only the ones a miyagi feature will call.
- Any use from the web UI, whose server is not inside the user's terminal.

## Decisions

### Strategy, picked by `detect()`

```python
class Terminal(Protocol):
    def open_pane(self, folder: Path, *, direction: str = "down") -> str | None: ...
    def send(self, text: str) -> str | None: ...
    def notify(self, title: str, body: str) -> str | None: ...
    def set_status(self, text: str) -> str | None: ...
    def clear_status(self) -> str | None: ...
```

Each returns `None` on success or a one-line reason it failed. `Plain`
returns `None` from all of them. `Cmux` takes a `run` callable (default:
`subprocess.run` with a 5 second timeout), so tests check the argument list
without cmux installed.

### Detect from the environment, not settings

Which terminal the user is in is a fact about this machine and this moment;
`settings.toml` is checked in with the instance. `CMUX_WORKSPACE_ID` set
means cmux. `MIYAGI_TERMINAL=none` turns it off.

### The commands

- `open_pane`: `cmux new-pane --direction <direction> --command 'cd <folder>'`,
  the folder through `shlex.quote`. (cmux's published reference shows
  `new-split <direction> --command`; the form above is the one the user
  runs, and it is one line to change.)
- `send`: `cmux send <text>`.
- `notify`: `cmux notify --title <title> --body <body>`.
- `set_status` / `clear_status`: `cmux set-status miyagi <text>` /
  `cmux clear-status miyagi`, one sidebar entry owned by miyagi.

Every command runs as an argument list, never through a shell.

## Risks / Trade-offs

- [cmux changes its CLI] → each command is one line with a test of its
  argument list; a failure is a printed line, never a broken command.
