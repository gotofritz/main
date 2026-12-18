# practice-sessions Specification

## Purpose

Takes the user through a kata step by step while they work in their own
tools: prepares the workspace, shows the prompt, times each step across
pauses and sittings, and records the user's verdict on each.

## Requirements

### Requirement: Runs and attempts
A run SHALL be one pass through a kata's steps in order; each step in a run is practised in one attempt, which goes through the step's prompts in order. A kata SHALL have at most one run in progress. At most one attempt SHALL be active (running or paused) at a time across all katas; others may be parked.

#### Scenario: Second active attempt
- **WHEN** an attempt is active and the user starts another kata
- **THEN** the system refuses, names the active attempt, and changes nothing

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

### Requirement: Workspace
The workspace SHALL be `work/<skillset>/<kata>/`. A new run SHALL empty it. Starting a step SHALL copy in the step's own starter files and then its first prompt's starter files and tests, overwriting files of the same name and keeping the user's other files, and write that prompt's `PROMPT.md`. A `.reference/` folder SHALL never be copied.

#### Scenario: New run clears old work
- **WHEN** the workspace holds the user's solution from an earlier run and a new run starts
- **THEN** the workspace holds only step 1's starter files, its first prompt's starter files and tests, and that prompt's `PROMPT.md`

#### Scenario: Steps build on each other
- **WHEN** the user wrote `solution.py` in step 1 and step 2 starts
- **THEN** `solution.py` is still there, next to step 2's first prompt's tests and `PROMPT.md`

### Requirement: Pause and resume
`miyagi pause` and `miyagi resume` SHALL pause the running attempt and resume the paused one, any number of times, without naming it.

#### Scenario: Pause
- **WHEN** an attempt is running and the user runs `miyagi pause`
- **THEN** it is paused from now

#### Scenario: Nothing to pause
- **WHEN** no attempt is running and the user runs `miyagi pause`
- **THEN** the system says so and changes nothing

### Requirement: Timebox and park
`miyagi start --timebox <duration>` SHALL set how long the user means to work in this sitting. `status` and the web UI SHALL show the time left, or the overrun once it is spent. `miyagi park` SHALL end the sitting without an outcome; the attempt stays on its step and prompt, so a user can stop anywhere in a step and pick up there another day.

#### Scenario: Timebox spent
- **WHEN** the user started with `--timebox 25m` and has worked 30 minutes unpaused
- **THEN** `miyagi status` shows the timebox overrun by 5 minutes and the attempt is still running

#### Scenario: Park
- **WHEN** the user runs `miyagi park` at prompt 2
- **THEN** no attempt is active, the attempt is parked at prompt 2 with its time so far, and its kata shows as in progress

### Requirement: Duration
An attempt's duration SHALL be the sum of the time it was running, across all its sittings, excluding pauses and the time it was parked, to the second.

#### Scenario: Two sittings
- **WHEN** an attempt runs 20 minutes, is parked overnight, then runs 15 minutes and is finished
- **THEN** its duration is 35 minutes

### Requirement: Finish a step
`miyagi done <outcome>` SHALL finish the active attempt with `easy`, `normal`, `hard` or `wrong` and an optional note, at whatever prompt it has reached, and record that prompt and the step's prompt count. Finishing a paused attempt SHALL end it when it was paused. Finishing the last step SHALL complete the run, whose outcome is its worst step outcome (`wrong` worst, then `hard`, `normal`, `easy`).

#### Scenario: Middle step
- **WHEN** the user finishes step 1 of 3 with `hard`
- **THEN** the step's attempt is finished as `hard`, the run stays in progress at step 2, and the log shows the run only once it is complete

#### Scenario: Finished before the last prompt
- **WHEN** the user runs `miyagi done hard` at prompt 3 of 5
- **THEN** the step is logged as `hard` having reached prompt 3 of 5

#### Scenario: Last step
- **WHEN** the steps of a run were `easy`, `hard` and now `normal`
- **THEN** the run is complete with outcome `hard`

#### Scenario: Invalid outcome
- **WHEN** the user runs `miyagi done meh`
- **THEN** the system refuses, lists the four outcomes, and the attempt stays active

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

### Requirement: Status
`miyagi status` SHALL show the active attempt (kata, step `k/n`, prompt `i/m`, running or paused, duration so far, timebox left or overrun) and every parked attempt with the prompt it reached.

#### Scenario: Status with nothing active
- **WHEN** no attempt is active and none is parked
- **THEN** the system says so and exits with status 0

#### Scenario: Prompt shown
- **WHEN** an attempt is running at prompt 2 of 4 of step 1 of 1
- **THEN** `miyagi status` shows `step 1/1, prompt 2/4`

### Requirement: Survives restarts
Runs and attempts SHALL be kept in the database, so they survive the terminal closing or the machine restarting; a running attempt keeps counting.

#### Scenario: Terminal closed
- **WHEN** the user starts an attempt, closes the terminal and runs `miyagi status` an hour later
- **THEN** the attempt is still running and its duration includes that hour

### Requirement: Advance through prompts
`miyagi advance` SHALL move the active attempt to its step's next prompt without stopping or restarting the clock: it SHALL copy that prompt's starter files and tests into the workspace (overwriting files of the same name, keeping the user's other files), write its `PROMPT.md`, and print it. On the last prompt it SHALL refuse and suggest `miyagi done`.

#### Scenario: Next prompt
- **WHEN** an attempt is running at prompt 1 of 3 and the user runs `miyagi advance`
- **THEN** the attempt is at prompt 2, still running with its time so far, and prompt 2's `PROMPT.md` and tests are in the workspace next to the user's files

#### Scenario: Last prompt
- **WHEN** the attempt is at the step's last prompt and the user runs `miyagi advance`
- **THEN** the system refuses, suggests `miyagi done <outcome>`, and changes nothing

#### Scenario: Advance with nothing active
- **WHEN** no attempt is active and the user runs `miyagi advance`
- **THEN** the system says so and changes nothing

### Requirement: Run the tests
`miyagi test` SHALL run the active prompt's test command (as `start` prints it) in the workspace, show its output, and exit with status 0 when it passes (exit status 0) and 1 otherwise. A kata without a test command SHALL say so and exit 0.

#### Scenario: Passing
- **WHEN** an attempt is active and its tests pass
- **THEN** `miyagi test` says so and exits with status 0

#### Scenario: Test with nothing active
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
