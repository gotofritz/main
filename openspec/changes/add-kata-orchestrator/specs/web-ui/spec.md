# Spec Delta

## Purpose

Offers the same katas, practice timer, log and schedule as the command line
in a plain local web page, for browsing and clicking instead of typing.

## ADDED Requirements

### Requirement: Local server
`miyagi serve` SHALL start a web server bound to `127.0.0.1` only, on port 8765 unless `--port` says otherwise, using the same root and database as the CLI. It SHALL require no login.

#### Scenario: Serve
- **WHEN** the user runs `miyagi serve`
- **THEN** the UI is reachable at `http://127.0.0.1:8765/` from this machine and not from another

#### Scenario: Port taken
- **WHEN** the port is in use
- **THEN** the system says so and exits with a non-zero status

### Requirement: Same behaviour as the CLI
Every action the web UI offers SHALL follow the same rules as its CLI command, and both SHALL see each other's changes on the next page load or command.

#### Scenario: Start in CLI, finish in browser
- **WHEN** the user runs `miyagi start python/fizzbuzz` and then finishes the attempt as `hard` in the web UI
- **THEN** the log holds one entry with outcome `hard`

#### Scenario: Rule refused
- **WHEN** the user starts an attempt in the web UI while another is open
- **THEN** the page shows the same refusal the CLI gives and nothing changes

### Requirement: Pages
The web UI SHALL offer: the kata tree with each kata's practice summary and schedule; a kata page with its details, artefact names and history; the open attempt with start, pause, resume, finish and abandon; what to practise next; and forms to create, edit, move and delete a kata and to add, edit and delete log entries.

#### Scenario: Practise from the next list
- **WHEN** the user opens the next list and starts an attempt on the first kata
- **THEN** the open attempt is shown, running, with the kata's folder path

#### Scenario: Open attempt always visible
- **WHEN** an attempt is open
- **THEN** every page shows its kata, whether it is running or paused, and its duration so far

### Requirement: Never touches artefacts
The web UI SHALL list a kata's artefact names but SHALL NOT show, edit or run their contents.

#### Scenario: Kata page
- **WHEN** the user opens a kata page
- **THEN** it lists the files in the kata's folder by name only
