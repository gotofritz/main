# Spec Delta

## MODIFIED Requirements

### Requirement: Abandon
`miyagi abandon` SHALL discard the active or named kata's current attempt, leaving the run at that step. `miyagi abandon --run` SHALL discard the whole run in progress and its attempts. `--restart` SHALL then start the same kata as `miyagi start` would, with the same `--timebox` and `--no-pane` options.

#### Scenario: Abandon attempt
- **WHEN** the user abandons step 2's attempt
- **THEN** it leaves no trace, and starting the kata starts a fresh attempt on step 2

#### Scenario: Abandon run
- **WHEN** the user runs `miyagi abandon --run python/fizzbuzz`
- **THEN** the kata has no run in progress and its log is as before the run began

#### Scenario: Abandon and restart the step
- **WHEN** the user runs `miyagi abandon --restart` on step 2's attempt
- **THEN** a fresh attempt on step 2 is running and its prompt is printed

#### Scenario: Abandon and restart the run
- **WHEN** the user runs `miyagi abandon --run --restart python/fizzbuzz`
- **THEN** a new run is running at step 1 with an emptied workspace
