# Spec Delta

## MODIFIED Requirements

### Requirement: Pages
The web UI SHALL offer: the kata tree with summaries and schedule; a kata page with its details, steps with their prompts, and history; the active attempt with its current prompt rendered and controls to start, pause, resume, advance to the next prompt, park, finish, abandon and reveal; what to practise next; and forms to create, move and delete katas, manage steps, and add, correct and delete log entries.

#### Scenario: Prompt rendered
- **WHEN** an attempt is active
- **THEN** its page shows the current prompt's `PROMPT.md` rendered as formatted text, code blocks included, with `prompt i/m`

#### Scenario: Advance
- **WHEN** an attempt is active at prompt 1 of 3 and the user presses Advance
- **THEN** the page shows prompt 2 and the attempt's clock is unchanged

#### Scenario: Active attempt always visible
- **WHEN** an attempt is active
- **THEN** every page shows its kata, step `k/n`, prompt `i/m`, whether it is running or paused, its duration so far and the timebox left or overrun
