## MODIFIED Requirements

### Requirement: Start or continue
`miyagi start <kata>` SHALL continue the kata's parked attempt at the prompt it had reached if there is one, else start an attempt on the first prompt of the next step of its run in progress, else start a new run at step 1, prompt 1. It SHALL print the current prompt and the workspace path. It SHALL refuse to start a step with no prompts yet, recording nothing and leaving the workspace alone.

#### Scenario: New run
- **WHEN** `python/fizzbuzz` has no run in progress and the user runs `miyagi start python/fizzbuzz`
- **THEN** a run starts, step 1's attempt is running at its first prompt, and that prompt and the workspace path are printed

#### Scenario: Next step
- **WHEN** step 1 of the run was finished and the user starts the kata again
- **THEN** an attempt on step 2 is running at its first prompt

#### Scenario: Continue parked
- **WHEN** step 2's attempt was parked at prompt 3 and the user starts the kata
- **THEN** that same attempt is running again at prompt 3, which is printed, and its workspace is untouched

#### Scenario: Step without prompts
- **WHEN** the next step has no prompts yet and the user starts the kata
- **THEN** the system refuses, says to add one with `miyagi prompt add`, and records nothing
