# practice-schedule Specification

## Purpose

Tells the user what to practise next, flash-card style: katas that went badly
come back soon, katas that went well come back later, unfinished katas are
picked up where they stopped, and katas never practised are offered too.

## Requirements

### Requirement: Boxes
Every kata SHALL sit in one of five boxes, with review intervals of 1, 3, 7, 14 and 30 days. A kata never practised SHALL have no box and be due at once.

#### Scenario: New kata
- **WHEN** the user creates a kata
- **THEN** it has no box and is due now

### Requirement: Run outcomes move katas between boxes
After each completed run, in time order, the kata's box SHALL change by the run's outcome: `wrong` to box 1, `hard` stays (box 1 from no box), `normal` up one, `easy` up two, never above box 5. Step results alone SHALL NOT move the box.

#### Scenario: Normal from new
- **WHEN** a kata's first run is `normal`
- **THEN** it is in box 1

#### Scenario: Easy twice
- **WHEN** a kata's runs are `easy` then `easy`
- **THEN** it is in box 4

#### Scenario: Wrong resets
- **WHEN** a kata in box 4 completes a run `wrong`
- **THEN** it is in box 1

#### Scenario: Run in progress
- **WHEN** a kata in box 3 has a run in progress with step 1 `wrong`
- **THEN** it stays in box 3 until the run completes

### Requirement: Due date
A kata's due date SHALL be the day of its latest completed run plus its box's interval. Box and due date SHALL be worked out from the log alone, so any change to the log changes them at once.

#### Scenario: Due after interval
- **WHEN** a kata's latest run, on 2026-12-01, left it in box 3
- **THEN** it is due on 2026-12-08

#### Scenario: Correction
- **WHEN** the user changes that run's only step outcome to `wrong`
- **THEN** the kata is in box 1 and due on 2026-12-02

### Requirement: What to practise next
`miyagi next` SHALL list first the katas with a run in progress, each with the step to do next (parked first), then katas due today or earlier, most overdue first, then never practised katas, oldest first. It SHALL show 5 unless asked for more, filter by skillset, and never list deleted or invalid katas.

#### Scenario: Big kata comes back in order
- **WHEN** a 4-step kata became due, the user did steps 1 and 2 yesterday, and runs `miyagi next` today
- **THEN** that kata is listed first with step 3 as the next thing to do

#### Scenario: Nothing due
- **WHEN** no kata is in progress or due
- **THEN** the system says so and names the kata due soonest and when

### Requirement: Schedule shown with the kata
`list`, `show` and the web UI SHALL show each kata's box, due date and any run in progress.

#### Scenario: Show
- **WHEN** the user runs `miyagi show python/fizzbuzz`
- **THEN** the output includes its box and due date
