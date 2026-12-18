# terminal-pane Specification

## Purpose

Opens a terminal pane in the practice workspace, so the user can start
typing as soon as a sitting starts, without setup outside cmux and without
getting in the way anywhere else.

## Requirements

### Requirement: Pane on start
`miyagi start` SHALL open a pane in the workspace after it prints the prompt, unless `--no-pane` is given. `miyagi advance` SHALL NOT open one.

#### Scenario: Start opens a pane
- **WHEN** the user runs `miyagi start python/fizzbuzz` inside cmux
- **THEN** a pane opens in `work/python/fizzbuzz/`

#### Scenario: No pane
- **WHEN** the user runs `miyagi start python/fizzbuzz --no-pane`
- **THEN** no pane opens

### Requirement: Pane on demand
`miyagi pane [kata]` SHALL open a pane in the named kata's workspace, or the active attempt's when no kata is named. With no kata and no active attempt, or in a plain terminal, it SHALL say so and exit with status 1.

#### Scenario: Active attempt
- **WHEN** an attempt on `python/fizzbuzz` is active and the user runs `miyagi pane`
- **THEN** a pane opens in `work/python/fizzbuzz/`

#### Scenario: No terminal
- **WHEN** the user runs `miyagi pane` outside cmux
- **THEN** the system says it knows no way to open a pane in this terminal and exits with status 1

### Requirement: Fails quietly
A pane that cannot be opened SHALL print the terminal's reason in one line to stderr and SHALL NOT change any state or the exit status of `start` or `abandon --restart`.

#### Scenario: cmux fails
- **WHEN** `cmux` exits non-zero during `miyagi start`
- **THEN** the attempt is started, one line says the pane could not be opened, and `start` exits with status 0
