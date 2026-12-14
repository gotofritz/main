# Spec Delta

## Purpose

Keeps the record of every finished practice attempt, lets the user fix it,
and reads it back as history and summaries so they can see what they have
practised, how often and how well.

## ADDED Requirements

### Requirement: Log entries
Each finished attempt SHALL be a log entry holding its kata, start time, finish time, duration, outcome, optional note, and who reported the outcome. In this change the reporter SHALL always be `user`.

#### Scenario: Entry after finishing
- **WHEN** the user finishes an attempt with outcome `normal`
- **THEN** the log holds an entry for that kata with its times, duration, outcome `normal` and reporter `user`

### Requirement: Add an entry after the fact
The system SHALL let the user add a log entry for practice they did without starting an attempt, giving the kata, outcome and duration, and optionally when it ended (default now) and a note.

#### Scenario: Forgot to start the timer
- **WHEN** the user runs `miyagi log add python/fizzbuzz easy --duration 25m`
- **THEN** the log holds an entry ending now, lasting 25 minutes, with outcome `easy`

#### Scenario: Back-dated entry
- **WHEN** the user adds an entry with `--at 2026-12-13T18:30`
- **THEN** the entry ends at that local time and starts its duration earlier

#### Scenario: Missing duration
- **WHEN** the user adds an entry without a duration
- **THEN** the system refuses and adds nothing

### Requirement: Correct or delete an entry
Every log entry SHALL have a short id shown in the history. The system SHALL let the user change an entry's outcome, duration or note, and delete an entry after confirmation.

#### Scenario: Fix an outcome
- **WHEN** the user runs `miyagi log edit 42 --outcome wrong`
- **THEN** entry 42 has outcome `wrong` and its other fields are unchanged

#### Scenario: Delete an entry
- **WHEN** the user runs `miyagi log rm 42 --yes`
- **THEN** entry 42 is gone from the history and the summaries

### Requirement: History
The system SHALL show log entries newest first, for all katas, one skillset or one kata, limited to the last 20 unless asked for more.

#### Scenario: History of one kata
- **WHEN** the user runs `miyagi log python/fizzbuzz`
- **THEN** the system shows that kata's entries newest first, each with id, date, duration, outcome and note

#### Scenario: Empty history
- **WHEN** the selection has no entries
- **THEN** the system says there is nothing logged yet

### Requirement: Practice summary
The system SHALL summarise a kata's log as: number of entries, last practised date, last outcome, count per outcome, and median duration. A skillset's summary SHALL add up its katas and name those never practised.

#### Scenario: Kata summary
- **WHEN** a kata has entries of 20, 30 and 40 minutes with outcomes `hard`, `normal`, `easy`, the last being `easy`
- **THEN** its summary shows 3 entries, last outcome `easy`, one of each of those outcomes, and a median of 30 minutes

#### Scenario: Skillset summary
- **WHEN** the user runs `miyagi stats python`
- **THEN** the system shows the totals for `python` and lists its katas that were never practised

### Requirement: Times shown in local time
The system SHALL store times unambiguously and show them in the machine's local time zone.

#### Scenario: Time zone change
- **WHEN** an entry was logged at 18:00 in Berlin and the user later views it with the machine set to London
- **THEN** it is shown as 17:00
