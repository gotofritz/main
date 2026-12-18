# terminal-integration Specification

## Purpose

Gives miyagi one way to act on the terminal it runs in (cmux for now) that
does nothing elsewhere and never breaks the command that uses it.

## Requirements

### Requirement: Detect the terminal
The system SHALL use the cmux terminal when the environment variable `CMUX_WORKSPACE_ID` is set, and a plain terminal otherwise. `MIYAGI_TERMINAL=none` SHALL force the plain terminal.

#### Scenario: Inside cmux
- **WHEN** `CMUX_WORKSPACE_ID` is set
- **THEN** the cmux terminal is used

#### Scenario: Elsewhere
- **WHEN** `CMUX_WORKSPACE_ID` is not set
- **THEN** the plain terminal is used, and every action does nothing and succeeds

#### Scenario: Turned off
- **WHEN** `CMUX_WORKSPACE_ID` is set and `MIYAGI_TERMINAL` is `none`
- **THEN** the plain terminal is used

### Requirement: Terminal actions
A terminal SHALL offer: open a pane in a folder (default direction down), send text, notify with a title and body, set a status line, and clear it. The cmux terminal SHALL run its `cmux` command as an argument list, not through a shell, with the folder shell-quoted inside `cd`.

#### Scenario: Open a pane
- **WHEN** the cmux terminal opens a pane in `/home/u/my katas/work/python/fizzbuzz`
- **THEN** it runs `cmux new-pane --direction down --command "cd '/home/u/my katas/work/python/fizzbuzz'"`

#### Scenario: Status
- **WHEN** the cmux terminal sets the status `fizzbuzz 1/3`
- **THEN** it runs `cmux set-status miyagi "fizzbuzz 1/3"`

### Requirement: Fails without breaking the caller
A terminal action that fails (the command is missing, exits non-zero, or takes more than 5 seconds) SHALL NOT raise; it SHALL return a one-line reason.

#### Scenario: cmux missing
- **WHEN** `CMUX_WORKSPACE_ID` is set but no `cmux` command is found
- **THEN** opening a pane returns a reason saying `cmux` was not found
