# Spec Delta

## Purpose

Tells the user which katas to practise next, flash-card style: katas that
went badly come back soon, katas that went well come back later, and katas
never practised are offered too.

## ADDED Requirements

### Requirement: Boxes
Every kata SHALL sit in one of five boxes, with review intervals of 1, 3, 7, 14 and 30 days. A kata never practised SHALL have no box and be due at once.

#### Scenario: New kata
- **WHEN** the user creates a kata
- **THEN** it has no box and is due now

### Requirement: Outcomes move katas between boxes
After each log entry, in time order, the kata's box SHALL change by its outcome: `wrong` to box 1, `hard` stays (box 1 from no box), `normal` up one, `easy` up two, never above box 5. A first entry SHALL start from no box, treated as box 0.

#### Scenario: Normal from new
- **WHEN** a kata's first entry is `normal`
- **THEN** it is in box 1

#### Scenario: Easy twice
- **WHEN** a kata's entries are `easy` then `easy`
- **THEN** it is in box 4

#### Scenario: Wrong resets
- **WHEN** a kata in box 4 gets an entry `wrong`
- **THEN** it is in box 1

#### Scenario: Capped at box 5
- **WHEN** a kata in box 5 gets an entry `easy`
- **THEN** it stays in box 5

### Requirement: Due date
A kata's due date SHALL be the day of its latest entry plus its box's interval. The box and due date SHALL be worked out from the log alone, so adding, editing or deleting an entry changes them at once.

#### Scenario: Due after its interval
- **WHEN** a kata's latest entry, on 2026-12-01, left it in box 3
- **THEN** it is due on 2026-12-08

#### Scenario: Correction changes the schedule
- **WHEN** the user edits that latest entry's outcome to `wrong`
- **THEN** the kata is in box 1 and due on 2026-12-02

### Requirement: What to practise next
The system SHALL list the katas due today or earlier, most overdue first, then never practised katas oldest created first, limited to 5 unless asked for more and filterable by skillset. Deleted katas SHALL never appear.

#### Scenario: Next
- **WHEN** the user runs `miyagi next`
- **THEN** the system shows up to 5 due katas, each with its box, due date and last outcome

#### Scenario: Next in one skillset
- **WHEN** the user runs `miyagi next python --count 10`
- **THEN** only due katas in `python` are shown, at most 10

#### Scenario: Nothing due
- **WHEN** no kata is due
- **THEN** the system says so and names the kata due soonest and when

### Requirement: Schedule shown with the kata
The kata list and a kata's details SHALL show its box and due date.

#### Scenario: Show
- **WHEN** the user runs `miyagi show python/fizzbuzz`
- **THEN** the output includes its box and due date
