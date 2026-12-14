# Spec Delta

## Purpose

Times one practice attempt on a kata while the user works on it in their own
tools, counting only the time not paused, and closes it with the user's own
verdict on how it went.

## ADDED Requirements

### Requirement: Start an attempt
The system SHALL start an attempt on a kata, recording the start time. At most one attempt SHALL be open (running or paused) at a time, across all katas. Starting SHALL print the kata's folder path so the user can go there.

#### Scenario: Start
- **WHEN** no attempt is open and the user runs `miyagi start python/fizzbuzz`
- **THEN** an attempt on `python/fizzbuzz` is running from now, and the kata's folder path is printed

#### Scenario: Another attempt is open
- **WHEN** an attempt is open and the user starts another
- **THEN** the system refuses, names the open attempt, and changes nothing

#### Scenario: Unknown kata
- **WHEN** the user starts an attempt on a kata not in the catalogue
- **THEN** the system refuses and changes nothing

### Requirement: Pause and resume
The system SHALL let the user pause a running attempt and resume a paused one, any number of times. Pause and resume act on the open attempt without naming it.

#### Scenario: Pause
- **WHEN** an attempt is running and the user runs `miyagi pause`
- **THEN** the attempt is paused from now

#### Scenario: Resume
- **WHEN** an attempt is paused and the user runs `miyagi resume`
- **THEN** the attempt is running again from now

#### Scenario: Nothing to pause
- **WHEN** no attempt is running and the user runs `miyagi pause`
- **THEN** the system says there is no running attempt and changes nothing

#### Scenario: Nothing to resume
- **WHEN** no attempt is paused and the user runs `miyagi resume`
- **THEN** the system says there is no paused attempt and changes nothing

### Requirement: Duration excludes pauses
An attempt's duration SHALL be the sum of the time it was running, from start to finish, excluding every paused stretch. Durations SHALL be kept to the second.

#### Scenario: One pause
- **WHEN** an attempt runs from 10:00 to 10:20, is paused until 11:00, and runs until 11:10 when it is finished
- **THEN** its duration is 30 minutes

### Requirement: Finish with an outcome
The system SHALL finish the open attempt with exactly one outcome: `easy`, `normal`, `hard` or `wrong`, and an optional note. Finishing a paused attempt SHALL end it at the moment it was paused. The finished attempt SHALL join the practice log, marked as reported by the user.

#### Scenario: Finish running attempt
- **WHEN** an attempt is running and the user runs `miyagi done hard --note "forgot modulo precedence"`
- **THEN** the attempt is finished now with outcome `hard`, its note and its duration, and no attempt is open

#### Scenario: Finish paused attempt
- **WHEN** an attempt was paused at 10:20 and the user runs `miyagi done easy` at 12:00
- **THEN** the attempt ends at 10:20 and the time since does not count

#### Scenario: Invalid outcome
- **WHEN** the user runs `miyagi done meh`
- **THEN** the system refuses, lists the four outcomes, and the attempt stays open

#### Scenario: Nothing open
- **WHEN** no attempt is open and the user runs `miyagi done easy`
- **THEN** the system says there is no open attempt

### Requirement: Abandon an attempt
The system SHALL let the user abandon the open attempt, which discards it without a trace in the practice log.

#### Scenario: Abandon
- **WHEN** an attempt is open and the user runs `miyagi abandon`
- **THEN** no attempt is open and the practice log is unchanged

### Requirement: Status of the open attempt
The system SHALL show the open attempt's kata, whether it is running or paused, when it started and its duration so far.

#### Scenario: Status while paused
- **WHEN** an attempt is paused and the user runs `miyagi status`
- **THEN** the system shows the kata, that it is paused, its start time and the running time counted so far

#### Scenario: Status with nothing open
- **WHEN** no attempt is open and the user runs `miyagi status`
- **THEN** the system says no attempt is open and exits with status 0

### Requirement: Open attempts survive restarts
An open attempt SHALL be kept in the database, so it survives the terminal closing or the machine restarting, and time keeps counting while it is running.

#### Scenario: Terminal closed
- **WHEN** the user starts an attempt, closes the terminal, and runs `miyagi status` an hour later in a new one
- **THEN** the attempt is still open and its duration includes that hour
