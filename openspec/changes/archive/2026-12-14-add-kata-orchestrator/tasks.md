# Tasks

## 1. Foundations

- [x] 1.1 Add `clock.py` (Clock protocol, SystemClock, FixedClock); verify with `tests/test_clock.py`
- [x] 1.2 Add `store.py`: SQLite with WAL and foreign keys, append-only migrations keyed by `user_version`, first migration with `kata`, `run`, `attempt`, `segment` and their partial unique indexes; verify with `tests/test_store.py` (fresh database migrates, reopen is a no-op, a second active attempt and a second unfinished run per kata are refused)
- [x] 1.3 Add the `miyagi` console script and a `cli.py` skeleton with `--root`; verify `uv run miyagi --help` exits 0 in `tests/test_cli.py`

## 2. Instance and catalogue

- [x] 2.1 Implement `init` and instance discovery (`--root`, `MIYAGI_ROOT`, nearest `.miyagi/`); verify the "Instance" and "Finding the instance" scenarios in `tests/test_instance.py`
- [x] 2.2 Implement reading katas (`kata.toml`, ordered steps, names) and `check`; verify the "Kata definition", "Step contents", "Names" and "Check definitions" scenarios
- [x] 2.3 Implement `new` and `step add|mv|rm` with renumbering; verify the "Create a kata" and "Manage steps" scenarios
- [x] 2.4 Implement `list`, `show`, `mv` (history follows by id, by hand too) and `rm` (history kept); verify their scenarios in `tests/services/test_catalogue.py`
- [x] 2.5 Wire the catalogue commands into the CLI; verify through `tests/test_cli.py` and add an instance and catalogue section to `README.md`

## 3. Practice sessions

- [x] 3.1 Implement runs and attempts: start/continue rules, one active attempt, workspace seeding (new run clears, steps overlay, no `.reference/`); verify the "Runs and attempts", "Start or continue" and "Workspace" scenarios with a FixedClock in `tests/services/test_sessions.py`
- [x] 3.2 Implement pause, resume, timebox, park and durations across sittings; verify the "Pause and resume", "Timebox and park" and "Duration" scenarios
- [x] 3.3 Implement done (step outcome, run completion with worst outcome), abandon (attempt and `--run`), status and reveal; verify the "Finish a step", "Abandon", "Status" and "Reference implementations stay hidden" scenarios
- [x] 3.4 Wire the session commands into the CLI; verify through `tests/test_cli.py`, including an attempt surviving a new process, and document them in `README.md`

## 4. Practice log

- [x] 4.1 Implement duration parsing (`25m`, `1h30m`, `90s`, bare minutes); verify with `tests/test_durations.py`
- [x] 4.2 Implement `log add`, correcting results (run outcome recomputed) and deleting runs; verify the "Log contents", "Add a run after the fact" and "Correct or delete" scenarios in `tests/services/test_log.py`
- [x] 4.3 Implement history and summaries with local-time display, including deleted katas; verify the "History", "Practice summary" and "Local time" scenarios
- [x] 4.4 Wire `log` and `stats` into the CLI; verify through `tests/test_cli.py` and document them in `README.md`

## 5. Practice schedule

- [x] 5.1 Implement the box fold and due date over completed runs; verify the "Boxes", "Run outcomes move katas between boxes" and "Due date" scenarios as table tests in `tests/services/test_schedule.py`
- [x] 5.2 Implement `next` (runs in progress at their next step, parked first, then due, then never practised; count and skillset filter) and the schedule in `list` and `show`; verify the "What to practise next" and "Schedule shown with the kata" scenarios
- [x] 5.3 Wire `next` into the CLI; verify through `tests/test_cli.py` and document it in `README.md`

## 6. Web UI

- [x] 6.1 Add Starlette, Jinja2, uvicorn and markdown-it-py (runtime) and httpx (dev) with `uv add`, vendor htmx, add `miyagi serve` on 127.0.0.1 with `--port`; verify the "Local server" scenarios in `tests/web/test_serve.py`
- [x] 6.2 Build the tree, kata, next and active-attempt pages with the rendered prompt and the active attempt on every page; verify with `TestClient` in `tests/web/test_pages.py`, including that no reference contents appear
- [x] 6.3 Add the attempt controls with htmx and the timebox notice; verify the "Same behaviour as the CLI" and "Timebox notice" scenarios in `tests/web/test_attempts.py`
- [x] 6.4 Add the kata, step and log forms; verify in `tests/web/test_forms.py` and document `miyagi serve` in `README.md`

## 7. Integration

- [x] 7.1 Run a full flow in a temporary instance (init, new, step add, start, pause, park, start, done per step, next, log, stats, mv, rm, history of the deleted kata) in `tests/test_end_to_end.py`, plus an attempt started in the CLI and finished through the web app; verify `make qa` passes

## Workflow follow-up

- Archive the change after its implementation PR merges, so its five specs land in `openspec/specs/`, before applying `add-kata-generation`.
