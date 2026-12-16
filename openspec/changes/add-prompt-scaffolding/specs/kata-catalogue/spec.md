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
- **THEN** `miyagi check` reports it with the naming rule
