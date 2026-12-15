# practice-log Specification

## Purpose

Keeps the record of every completed run and its steps, lets the user fix it,
and reads it back as history and summaries so they can see what they have
practised, how often and how well.

## Requirements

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

### Requirement: Add a run after the fact
`miyagi log add <kata> <outcome> --duration <d>` SHALL log a completed run done without miyagi's timer, as one result covering the whole kata, ending now or at `--at`, with an optional note.

#### Scenario: Forgot the timer
- **WHEN** the user runs `miyagi log add python/fizzbuzz easy --duration 25m`
- **THEN** the log holds a run ending now, lasting 25 minutes, with outcome `easy`

#### Scenario: Missing duration
- **WHEN** the user adds a run without a duration
- **THEN** the system refuses and adds nothing

### Requirement: Correct or delete
Every run and step result SHALL have a short id shown in the history. The user SHALL be able to change a result's outcome, duration or note, which recomputes its run's outcome and duration, and to delete a run after confirmation.

#### Scenario: Fix a step outcome
- **WHEN** the user changes the only `hard` step of a run to `easy` and the others are `easy`
- **THEN** the run's outcome becomes `easy`

#### Scenario: Delete a run
- **WHEN** the user runs `miyagi log rm 42 --yes`
- **THEN** run 42 is gone from the history, the summaries and the schedule

### Requirement: History
`miyagi log` SHALL show runs newest first, for all katas, a skillset or a kata, limited to 20 unless asked for more, each with its steps' results. Runs of deleted katas SHALL be shown and marked as such.

#### Scenario: Kata history
- **WHEN** the user runs `miyagi log python/fizzbuzz`
- **THEN** the system shows that kata's runs newest first, each with date, duration, outcome and step results

#### Scenario: Empty
- **WHEN** the selection has no runs
- **THEN** the system says nothing is logged yet

### Requirement: Practice summary
The system SHALL summarise a kata as: completed runs, last practised date, last outcome, count per outcome, median run duration, and the step reached by a run in progress. `miyagi stats [skillset]` SHALL add these up and name katas never practised.

#### Scenario: Kata summary
- **WHEN** a kata has runs of 20, 30 and 40 minutes with outcomes `hard`, `normal`, `easy`, the last `easy`
- **THEN** its summary shows 3 runs, last outcome `easy`, one of each outcome, and a median of 30 minutes

### Requirement: Local time
Times SHALL be stored unambiguously and shown in the machine's local time zone.

#### Scenario: Time zone change
- **WHEN** a run was logged at 18:00 in Berlin and is viewed with the machine set to London
- **THEN** it is shown as 17:00
