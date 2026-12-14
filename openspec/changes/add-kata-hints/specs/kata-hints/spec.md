# Spec Delta

## Purpose

Gives the user graded hints from a language model while they practise a
step, nudging before explaining and never handing over the reference, and
keeps practice going when no model is available.

## ADDED Requirements

### Requirement: Ask for a hint
`miyagi hint [question]` SHALL ask the `hint` provider for a hint on the active attempt's step and print it. The web UI SHALL offer the same on the active attempt. The timer SHALL keep running.

#### Scenario: Hint
- **WHEN** an attempt is running and the user runs `miyagi hint`
- **THEN** the system prints a hint for that step and the attempt is still running

#### Scenario: No active attempt
- **WHEN** no attempt is active
- **THEN** the system says so and calls no provider

### Requirement: Levels
Hints on one attempt SHALL go one level deeper each time, from 1 (a nudge) to 2 (the approach) to 3 (a near-solution), and stay at 3. A hint SHALL NOT include the reference implementation verbatim. `--level <n>` SHALL ask for a level directly.

#### Scenario: Second hint goes deeper
- **WHEN** the user asked one hint on this attempt and asks another
- **THEN** the second is a level 2 hint

### Requirement: What the model sees
The provider SHALL receive the step's prompt, its tests, its reference implementation, the files in the workspace (text files only, at most 200 KB in all, largest left out first with a note), the hints already given on this attempt, and the user's question if any.

#### Scenario: Question about own code
- **WHEN** the user runs `miyagi hint "why does test_empty fail?"`
- **THEN** the provider receives that question with the current workspace files

### Requirement: Hints are recorded
Each hint SHALL be recorded on its attempt with its level, question and text. The log SHALL show how many hints each step used and their highest level. `miyagi hint --history` SHALL show the hints of the active attempt again without calling the provider.

#### Scenario: Log shows hints
- **WHEN** the user took two hints on step 1 and finished the run
- **THEN** the run's history shows step 1 with 2 hints, highest level 2

### Requirement: Fails gracefully
If no `hint` provider is configured, or it is unreachable, slow (over 20 s), or fails, the system SHALL say so in one line, record no hint, leave the attempt as it was, and exit non-zero. The web UI SHALL show the same message in place of the hint.

#### Scenario: Local model not running
- **WHEN** the `hint` provider is a local server that is not running
- **THEN** the system says hints are unavailable because the provider is unreachable, and the attempt is still running

#### Scenario: Nothing configured
- **WHEN** no `hint` provider is set
- **THEN** the system says hints are not configured and how to set them up
