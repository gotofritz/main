# Spec Delta

## Purpose

Opens a terminal pane in the practice workspace, so the user can start
typing as soon as a sitting starts, without setup outside cmux and without
getting in the way anywhere else.

## ADDED Requirements

### Requirement: Detect the terminal
The system SHALL use the cmux integration when `CMUX_WORKSPACE_ID` is set and `cmux` is on the `PATH`, and no integration otherwise. `MIYAGI_TERMINAL=none` SHALL turn the integration off.

#### Scenario: Inside cmux
- **WHEN** `CMUX_WORKSPACE_ID` is set and `cmux` is on the `PATH`
- **THEN** the cmux integration is used

#### Scenario: Plain terminal
- **WHEN** `CMUX_WORKSPACE_ID` is not set
- **THEN** no pane is opened and nothing about it is printed

### Requirement: Open a pane in the workspace
The cmux integration SHALL run `cmux new-pane --direction down --command 'cd <workspace>'`, with the workspace's absolute path shell-quoted, as an argument list and not through a shell.

#### Scenario: Path with a space
- **WHEN** the workspace is `/home/u/my katas/work/python/fizzbuzz`
- **THEN** the command's `--command` argument is `cd '/home/u/my katas/work/python/fizzbuzz'`

### Requirement: Pane on start
`miyagi start` SHALL open a pane in the workspace after it prints the prompt, unless `--no-pane` is given. `miyagi advance` SHALL NOT open one.

#### Scenario: Start opens a pane
- **WHEN** the user runs `miyagi start python/fizzbuzz` inside cmux
- **THEN** a pane opens in `work/python/fizzbuzz/`

#### Scenario: No pane
- **WHEN** the user runs `miyagi start python/fizzbuzz --no-pane`
- **THEN** no pane opens

### Requirement: Pane on demand
`miyagi pane [kata]` SHALL open a pane in the named kata's workspace, or the active attempt's when no kata is named. With no kata and no active attempt, or outside a known terminal, it SHALL say so and exit with status 1.

#### Scenario: Active attempt
- **WHEN** an attempt on `python/fizzbuzz` is active and the user runs `miyagi pane`
- **THEN** a pane opens in `work/python/fizzbuzz/`

#### Scenario: No terminal
- **WHEN** the user runs `miyagi pane` outside cmux
- **THEN** the system says no terminal integration was found and exits with status 1

### Requirement: Fails quietly
A pane that cannot be opened (missing binary, non-zero exit, more than 5 seconds) SHALL print one line to stderr and SHALL NOT change any state or the exit status of `start` or `abandon --restart`.

#### Scenario: cmux fails
- **WHEN** `cmux` exits non-zero during `miyagi start`
- **THEN** the attempt is started, one line says the pane could not be opened, and `start` exits with status 0
