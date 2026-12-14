# practice-sessions Specification

## Purpose

Takes the user through a kata step by step while they work in their own
tools: prepares the workspace, shows the prompt, times each step across
pauses and sittings, and records the user's verdict on each.

## Requirements

### Requirement: Runs and attempts
A run SHALL be one pass through a kata's steps in order; each step in a run is practised in one attempt. A kata SHALL have at most one run in progress. At most one attempt SHALL be active (running or paused) at a time across all katas; others may be parked.

#### Scenario: Second active attempt
- **WHEN** an attempt is active and the user starts another kata
- **THEN** the system refuses, names the active attempt, and changes nothing

### Requirement: Start or continue
`miyagi start <kata>` SHALL continue the kata's parked attempt if there is one, else start an attempt on the next step of its run in progress, else start a new run at step 1. It SHALL print the step's prompt and the workspace path.

#### Scenario: New run
- **WHEN** `python/fizzbuzz` has no run in progress and the user runs `miyagi start python/fizzbuzz`
- **THEN** a run starts, step 1's attempt is running, and its prompt and workspace path are printed

#### Scenario: Next step
- **WHEN** step 1 of the run was finished and the user starts the kata again
- **THEN** an attempt on step 2 is running

#### Scenario: Continue parked
- **WHEN** step 2's attempt is parked and the user starts the kata
- **THEN** that same attempt is running again and its workspace is untouched

### Requirement: Workspace
The workspace SHALL be `work/<skillset>/<kata>/`. A new run SHALL empty it. Starting a step SHALL copy in its starter files and tests, overwriting files of the same name and keeping the user's other files, and write its `PROMPT.md`. A `.reference/` folder SHALL never be copied.

#### Scenario: New run clears old work
- **WHEN** the workspace holds the user's solution from an earlier run and a new run starts
- **THEN** the workspace holds only step 1's starter files, tests and `PROMPT.md`

#### Scenario: Steps build on each other
- **WHEN** the user wrote `solution.py` in step 1 and step 2 starts
- **THEN** `solution.py` is still there, next to step 2's tests and `PROMPT.md`

### Requirement: Pause and resume
`miyagi pause` and `miyagi resume` SHALL pause the running attempt and resume the paused one, any number of times, without naming it.

#### Scenario: Pause
- **WHEN** an attempt is running and the user runs `miyagi pause`
- **THEN** it is paused from now

#### Scenario: Nothing to pause
- **WHEN** no attempt is running and the user runs `miyagi pause`
- **THEN** the system says so and changes nothing

### Requirement: Timebox and park
`miyagi start --timebox <duration>` SHALL set how long the user means to work in this sitting. `status` and the web UI SHALL show the time left, or the overrun once it is spent. `miyagi park` SHALL end the sitting without an outcome; the attempt stays on its step.

#### Scenario: Timebox spent
- **WHEN** the user started with `--timebox 25m` and has worked 30 minutes unpaused
- **THEN** `miyagi status` shows the timebox overrun by 5 minutes and the attempt is still running

#### Scenario: Park
- **WHEN** the user runs `miyagi park`
- **THEN** no attempt is active, the attempt is parked with its time so far, and its kata shows as in progress

### Requirement: Duration
An attempt's duration SHALL be the sum of the time it was running, across all its sittings, excluding pauses and the time it was parked, to the second.

#### Scenario: Two sittings
- **WHEN** an attempt runs 20 minutes, is parked overnight, then runs 15 minutes and is finished
- **THEN** its duration is 35 minutes

### Requirement: Finish a step
`miyagi done <outcome>` SHALL finish the active attempt with `easy`, `normal`, `hard` or `wrong` and an optional note. Finishing a paused attempt SHALL end it when it was paused. Finishing the last step SHALL complete the run, whose outcome is its worst step outcome (`wrong` worst, then `hard`, `normal`, `easy`).

#### Scenario: Middle step
- **WHEN** the user finishes step 1 of 3 with `hard`
- **THEN** the step is logged as `hard` and the run stays in progress at step 2

#### Scenario: Last step
- **WHEN** the steps of a run were `easy`, `hard` and now `normal`
- **THEN** the run is complete with outcome `hard`

#### Scenario: Invalid outcome
- **WHEN** the user runs `miyagi done meh`
- **THEN** the system refuses, lists the four outcomes, and the attempt stays active

### Requirement: Abandon
`miyagi abandon` SHALL discard the active or named kata's current attempt, leaving the run at that step. `miyagi abandon --run` SHALL discard the whole run in progress and its attempts.

#### Scenario: Abandon attempt
- **WHEN** the user abandons step 2's attempt
- **THEN** it leaves no trace, and starting the kata starts a fresh attempt on step 2

#### Scenario: Abandon run
- **WHEN** the user runs `miyagi abandon --run python/fizzbuzz`
- **THEN** the kata has no run in progress and its log is as before the run began

### Requirement: Status
`miyagi status` SHALL show the active attempt (kata, step `k/n`, running or paused, duration so far, timebox left or overrun) and every parked attempt.

#### Scenario: Nothing active
- **WHEN** no attempt is active and none is parked
- **THEN** the system says so and exits with status 0

### Requirement: Survives restarts
Runs and attempts SHALL be kept in the database, so they survive the terminal closing or the machine restarting; a running attempt keeps counting.

#### Scenario: Terminal closed
- **WHEN** the user starts an attempt, closes the terminal and runs `miyagi status` an hour later
- **THEN** the attempt is still running and its duration includes that hour
