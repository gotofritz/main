# Spec Delta

## ADDED Requirements

### Requirement: Run the tests
`miyagi test` SHALL run the active prompt's test command (as `start` prints it) in the workspace, show its output, and exit with status 0 when it passes (exit status 0) and 1 otherwise. A kata without a test command SHALL say so and exit 0.

#### Scenario: Passing
- **WHEN** an attempt is active and its tests pass
- **THEN** `miyagi test` says so and exits with status 0

#### Scenario: Nothing active
- **WHEN** no attempt is active
- **THEN** `miyagi test` says so and exits with status 1

### Requirement: Green before moving on
`miyagi advance` and `miyagi done <outcome>` SHALL first run the tests as `miyagi test` does and refuse, changing nothing and suggesting `--force`, when they fail. `--force` SHALL skip the tests, and so SHALL `done wrong`. A kata without a test command SHALL never be refused.

#### Scenario: Advance on failing tests
- **WHEN** the tests fail and the user runs `miyagi advance`
- **THEN** the system refuses, suggests `--force`, and the attempt stays at its prompt

#### Scenario: Done on failing tests
- **WHEN** the tests fail and the user runs `miyagi done easy`
- **THEN** the system refuses and the attempt stays active

#### Scenario: Forced
- **WHEN** the tests fail and the user runs `miyagi advance --force`
- **THEN** the attempt moves to the next prompt

#### Scenario: Wrong needs no green
- **WHEN** the tests fail and the user runs `miyagi done wrong`
- **THEN** the step is logged as `wrong` without running the tests
