# web-ui Specification

## Purpose

Offers the same katas, steps, practice timer, log and schedule as the
command line in a plain local web page, for reading prompts, browsing and
clicking instead of typing.

## Requirements

### Requirement: Local server
`miyagi serve` SHALL start a web server for the instance, bound to `127.0.0.1` only, on port 7531 unless `--port` says otherwise. It SHALL require no login.

#### Scenario: Serve
- **WHEN** the user runs `miyagi serve`
- **THEN** the UI is reachable at `http://127.0.0.1:7531/` from this machine and not from another

#### Scenario: Port taken
- **WHEN** the port is in use
- **THEN** the system says so and exits with a non-zero status

### Requirement: Same behaviour as the CLI
Every action in the web UI SHALL follow the same rules as its CLI command, and each SHALL see the other's changes on the next page load or command.

#### Scenario: Start in CLI, finish in browser
- **WHEN** the user runs `miyagi start python/fizzbuzz` and finishes the step as `hard` in the web UI
- **THEN** the log holds that step's result as `hard`

#### Scenario: Refusal
- **WHEN** the user starts a kata in the web UI while another attempt is active
- **THEN** the page shows the same refusal as the CLI and nothing changes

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

### Requirement: Timebox notice
When a running attempt's timebox is spent, an open page of the web UI SHALL show a visible notice without the user reloading.

#### Scenario: Timebox spent with the page open
- **WHEN** the page is open and the timebox runs out
- **THEN** the page shows that the timebox is spent and offers to park or finish

### Requirement: Never shows reference or work
The web UI SHALL NOT show the contents of a `.reference/` folder except through reveal, nor show or edit the files in a workspace. It SHALL run the workspace's tests only as advance and finish do in the CLI, without `--force`.

#### Scenario: Kata page
- **WHEN** the user opens a kata page
- **THEN** it shows each step's prompt and file names but no reference contents

#### Scenario: Failing tests in the browser
- **WHEN** the tests fail and the user presses Advance
- **THEN** the page shows the refusal and the attempt stays at its prompt
