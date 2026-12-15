# Spec Delta

## MODIFIED Requirements

### Requirement: Log contents
The log SHALL hold every completed run: kata, start, finish, total duration and outcome, and for each step its outcome, duration, note, whether its reference was revealed, the prompt it reached out of its prompt count, and who reported the outcome (always `user` in this change). A result logged before prompts existed, or added after the fact, SHALL count as having reached its only prompt.

#### Scenario: Run logged
- **WHEN** the user finishes the last step of a run
- **THEN** the log holds the run with each step's result and the run's outcome

#### Scenario: Wrong counts
- **WHEN** a run completes with outcome `wrong`
- **THEN** it is a completed run like any other and counts as practice

#### Scenario: Stopped early
- **WHEN** a step was finished at prompt 3 of 5
- **THEN** `miyagi log` shows that step result with `3/5 prompts`
