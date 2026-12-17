## MODIFIED Requirements

### Requirement: Names
Skillset, kata, step and prompt slug names SHALL be lower-case kebab-case (`[a-z0-9]+(-[a-z0-9]+)*`). When the user creates or moves something, the system SHALL slugify the name given: accents dropped, lower case, every run of other characters one hyphen, trimmed. A name with nothing left SHALL be refused with the naming rule, writing nothing. Existing katas and hand-made folders SHALL already follow the rule.

#### Scenario: Loose name
- **WHEN** the user creates kata `Real Python/Fizz Buzz`
- **THEN** the kata is created as `real-python/fizz-buzz`

#### Scenario: Loose prompt name
- **WHEN** the user runs `miyagi prompt add real-python/concurrency 1 Non-concurrent`
- **THEN** the prompt is created as `non-concurrent`

#### Scenario: Invalid name
- **WHEN** the user creates kata `python/!!!`
- **THEN** the system refuses, writes nothing, and explains the naming rule

#### Scenario: Invalid prompt folder
- **WHEN** a step holds `prompts/Pool/`
- **THEN** `miyagi source-check` reports it with the naming rule

### Requirement: Step contents
A step SHALL be one sitting of practice, meant to take about 20–30 minutes, made of prompts in order; a kata that fits in one sitting SHALL have a single step. Its prompts SHALL be folders `prompts/<NN>-<slug>/`, taken in the order of `NN`. Other files in the step SHALL be starter files for the whole step. A step with no prompt folders SHALL be valid, with no prompts yet.

#### Scenario: Minimal step
- **WHEN** a step holds only `prompts/01-parse/PROMPT.md`
- **THEN** the kata is valid and the step can be practised as a step with one prompt

#### Scenario: Step with prompts
- **WHEN** `steps/01-threads/` holds `prompts/01-pool/PROMPT.md` and `prompts/02-thread-local/PROMPT.md`
- **THEN** step 1 has two prompts, `pool` then `thread-local`

#### Scenario: Both forms
- **WHEN** a step folder holds a `PROMPT.md` of its own, outside `prompts/`
- **THEN** `miyagi source-check` reports the step, saying the file belongs in `prompts/NN-<slug>/`, and the kata is skipped as invalid

#### Scenario: Step without prompts
- **WHEN** `steps/02-evaluate/` is empty, or holds an empty `prompts/`
- **THEN** the kata is valid, and `show` and the web UI say step 2 has no prompts yet

### Requirement: Create a kata
`miyagi new <skillset>/<kata>` SHALL write `kata.toml` with a new id, the given title (default: the kata name), description, language and test command, and a first step `01-start` with no prompts: an empty `prompts/` holding only a `.gitkeep`, so git keeps it. It SHALL refuse an address that is taken.

#### Scenario: Create
- **WHEN** the user runs `miyagi new python/fizzbuzz --language python --test-command "pytest" --description "Classic warm-up"`
- **THEN** `katas/python/fizzbuzz/kata.toml` exists with those values, and `katas/python/fizzbuzz/steps/01-start/` holds only `prompts/.gitkeep`

#### Scenario: Address taken
- **WHEN** the user creates a kata whose folder already exists
- **THEN** the system refuses and changes nothing

### Requirement: Manage steps
The system SHALL add a step with no prompts yet, holding only `prompts/.gitkeep`, at the end or at a given position, remove a step, and move a step to another position, renumbering step folders so their numbers stay contiguous. A kata SHALL keep at least one step. Steps can also be added by hand as folders.

#### Scenario: Add a step
- **WHEN** the user runs `miyagi step add python/fizzbuzz evaluate`
- **THEN** `steps/02-evaluate/` exists and holds only `prompts/.gitkeep`

#### Scenario: Move a step
- **WHEN** the user moves step 3 of 3 to position 1
- **THEN** it becomes `01-…` and the other two are renumbered `02-…` and `03-…` in their old order

#### Scenario: Last step
- **WHEN** the user removes the only step of a kata
- **THEN** the system refuses

### Requirement: Prompt contents
A prompt folder SHALL hold `PROMPT.md` (what to do), any starter files, its tests, and a `.reference/` folder with the reference implementation as it stands after that prompt. Only `PROMPT.md` is required.

#### Scenario: Prompt without PROMPT.md
- **WHEN** `prompts/02-thread-local/` holds tests but no `PROMPT.md`
- **THEN** `miyagi source-check` reports the prompt and the kata is skipped as invalid

### Requirement: Check definitions
`miyagi source-check` SHALL report every kata whose definition is invalid (unreadable or incomplete `kata.toml`, no steps, a prompt folder without `PROMPT.md`, a `PROMPT.md` outside `prompts/`, a duplicate id, a bad name) with the file at fault, and exit non-zero if any. Other commands SHALL skip an invalid kata with a warning rather than fail.

#### Scenario: Missing prompt
- **WHEN** `steps/02-evaluate/prompts/01-parse/` has no `PROMPT.md`
- **THEN** `miyagi source-check` names that folder and exits with a non-zero status

## ADDED Requirements

### Requirement: Keeping empty steps in git
A step with no prompts made by miyagi SHALL hold `prompts/.gitkeep`. A `.gitkeep` SHALL never count as a file of a step or prompt, nor be copied to the workspace or a `source-verify` scratch folder.

#### Scenario: Ignored
- **WHEN** a step's `prompts/` and its prompt folder hold a `.gitkeep` and the user starts it
- **THEN** `show` lists no `.gitkeep` and the workspace has none
