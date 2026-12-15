# Spec Delta

## MODIFIED Requirements

### Requirement: Step contents
A step SHALL be one sitting of practice, meant to take about 20–30 minutes, made of one or more prompts in order; a kata that fits in one sitting SHALL have a single step. A step folder SHALL hold either `PROMPT.md` (a step with one prompt) or prompt folders `prompts/<NN>-<slug>/`, taken in the order of `NN`, but not both. Other files in a step with `prompts/` SHALL be starter files for the whole step.

#### Scenario: Minimal step
- **WHEN** a step holds only `PROMPT.md`
- **THEN** the kata is valid and the step can be practised as a step with one prompt

#### Scenario: Step with prompts
- **WHEN** `steps/01-threads/` holds `prompts/01-pool/PROMPT.md` and `prompts/02-thread-local/PROMPT.md`
- **THEN** step 1 has two prompts, `pool` then `thread-local`

#### Scenario: Both forms
- **WHEN** a step folder holds both `PROMPT.md` and `prompts/`
- **THEN** `miyagi check` reports the step and the kata is skipped as invalid

## ADDED Requirements

### Requirement: Prompt contents
A prompt folder SHALL hold `PROMPT.md` (what to do), any starter files, its tests, and a `.reference/` folder with the reference implementation as it stands after that prompt. Only `PROMPT.md` is required.

#### Scenario: Prompt without PROMPT.md
- **WHEN** `prompts/02-thread-local/` holds tests but no `PROMPT.md`
- **THEN** `miyagi check` reports the prompt and the kata is skipped as invalid

## MODIFIED Requirements

### Requirement: Names
Skillset, kata, step and prompt slug names SHALL be lower-case kebab-case (`[a-z0-9]+(-[a-z0-9]+)*`). The system SHALL refuse any other name and say what is allowed.

#### Scenario: Invalid name
- **WHEN** the user creates kata `python/Fizz Buzz`
- **THEN** the system refuses, writes nothing, and explains the naming rule

#### Scenario: Invalid prompt folder
- **WHEN** a step holds `prompts/Pool/`
- **THEN** `miyagi check` reports it with the naming rule

### Requirement: List and show katas
`miyagi list` SHALL show katas grouped by skillset with title, step count, practice summary and schedule, filterable by skillset. `miyagi show` SHALL add the description, language, test command, steps with their prompts in order, and where a run in progress stands.

#### Scenario: Show
- **WHEN** the user runs `miyagi show python/fizzbuzz`
- **THEN** the system shows its details and its steps in order, without any reference implementation

#### Scenario: Show prompts
- **WHEN** the user runs `miyagi show python/concurrency` for a kata whose single step has three prompts
- **THEN** the step is listed with its three prompts in order, each with its files

### Requirement: Reference implementations stay hidden
The system SHALL never show, print or copy a `.reference/` folder except through `miyagi reveal`, which shows the reference of the active attempt's current prompt and records on the attempt that it was revealed.

#### Scenario: Reveal
- **WHEN** an attempt is active at prompt 2 of its step and the user runs `miyagi reveal`
- **THEN** the system prints prompt 2's reference files and the attempt is marked as revealed

#### Scenario: Nothing to reveal
- **WHEN** the active prompt has no `.reference/`
- **THEN** the system says so and marks nothing
