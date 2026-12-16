# Tasks

## 1. Terminal integration

- [ ] 1.1 Add `src/miyagi/terminal.py`: detection from the environment and `MIYAGI_TERMINAL`, and the cmux argument list; verify "Detect the terminal" and "Open a pane in the workspace" in `tests/test_terminal.py` with a fake runner
- [ ] 1.2 Run the command with a 5 second timeout and turn every failure into one message; verify "Fails quietly"

## 2. Commands

- [ ] 2.1 Open a pane at the end of `start`, with `--no-pane`; verify "Pane on start" in `tests/test_cli.py`
- [ ] 2.2 Add `miyagi pane [kata]`; verify "Pane on demand"
- [ ] 2.3 Add `--restart` (with `--timebox`, `--no-pane`) to `abandon`; verify the restart scenarios of "Abandon"

## 3. Docs

- [ ] 3.1 User guide: Start section, abandon, a "Terminal integration" section and the command table; AGENTS.md invariant on what miyagi runs
- [ ] 3.2 `make qa` passes and the change validates
