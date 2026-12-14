# Tasks

## 1. Foundations

- [ ] 1.1 Add `clock.py` (Clock protocol, SystemClock, FixedClock) and verify with `tests/test_clock.py`
- [ ] 1.2 Add `paths.py`: root resolution (`--root`, `MIYAGI_ROOT`, `~/katas`), kata folder paths and kebab-case name validation; verify with `tests/test_paths.py` covering the "Kata root location" and "Names" scenarios
- [ ] 1.3 Add `store.py`: open `<root>/.miyagi/miyagi.db`, WAL and foreign keys, append-only migrations keyed by `user_version`, first migration with the `kata`, `attempt` and `segment` tables; verify with `tests/test_store.py` (fresh database migrates, reopening is a no-op, a second open attempt and a second live kata at one address are refused by the indexes)
- [ ] 1.4 Add the `miyagi` console script in `pyproject.toml` and a `cli.py` skeleton with `--root` and `--help`; verify `uv run miyagi --help` exits 0 in `tests/test_cli.py`

## 2. Kata catalogue

- [ ] 2.1 Implement create (folder, seed README, metadata, all or nothing, adopting an existing folder) and verify the "Create a kata" scenarios in `tests/services/test_catalogue.py`
- [ ] 2.2 Implement list with practice summary and untracked/missing markers, and show with artefacts; verify the "List katas", "Show a kata" and "Folders and metadata stay consistent" scenarios
- [ ] 2.3 Implement edit, move (folder rename rolled back on database failure) and delete (keeps history, confirmation, `--yes`, `--keep-files`, address reuse); verify their scenarios
- [ ] 2.4 Wire `new`, `list`, `show`, `edit`, `mv`, `rm` into the CLI with non-zero exits on refusal; verify through `tests/test_cli.py`, and add a usage section for them to `README.md`

## 3. Practice sessions

- [ ] 3.1 Implement start, pause, resume and status on segments, with the one-open-attempt rule; verify the "Start an attempt", "Pause and resume" and "Status" scenarios with a FixedClock in `tests/services/test_sessions.py`
- [ ] 3.2 Implement done (outcome, note, finishing a paused attempt at its pause time, duration from segments) and abandon; verify the "Duration excludes pauses", "Finish with an outcome" and "Abandon" scenarios
- [ ] 3.3 Wire `start`, `pause`, `resume`, `status`, `done`, `abandon` into the CLI; verify through `tests/test_cli.py`, including an open attempt surviving a new process, and document them in `README.md`

## 4. Practice log

- [ ] 4.1 Implement duration parsing (`25m`, `1h30m`, `90s`, bare minutes) and verify with `tests/test_durations.py`
- [ ] 4.2 Implement `log add`, `log edit`, `log rm` and verify the "Add an entry after the fact" and "Correct or delete an entry" scenarios in `tests/services/test_log.py`
- [ ] 4.3 Implement history and kata/skillset summaries (count, last date and outcome, per-outcome counts, median duration, never practised) with local-time display; verify the "History", "Practice summary" and "Times shown in local time" scenarios
- [ ] 4.4 Wire `log` and `stats` into the CLI; verify through `tests/test_cli.py` and document them in `README.md`

## 5. Practice schedule

- [ ] 5.1 Implement the box fold and due date from a kata's entries; verify the "Boxes", "Outcomes move katas between boxes" and "Due date" scenarios as table tests in `tests/services/test_schedule.py`
- [ ] 5.2 Implement the next list (overdue first, then never practised, skillset filter, count, nothing-due message) and box and due date in `list` and `show`; verify the "What to practise next" and "Schedule shown with the kata" scenarios
- [ ] 5.3 Wire `next` into the CLI; verify through `tests/test_cli.py` and document it in `README.md`

## 6. Web UI

- [ ] 6.1 Add Starlette, Jinja2 and uvicorn (runtime) and httpx (dev) with `uv add`, vendor htmx under `web/static/`, and add `miyagi serve` bound to 127.0.0.1 with `--port`; verify the "Local server" scenarios in `tests/web/test_serve.py`
- [ ] 6.2 Build the kata tree, kata page (artefact names only) and next list pages, with the open attempt on every page; verify with `TestClient` in `tests/web/test_pages.py`
- [ ] 6.3 Add the attempt controls (start, pause, resume, finish, abandon) with htmx swaps, showing service refusals as the CLI does; verify the "Same behaviour as the CLI" scenarios in `tests/web/test_attempts.py`
- [ ] 6.4 Add the forms to create, edit, move and delete katas and to add, edit and delete log entries; verify in `tests/web/test_forms.py` and document `miyagi serve` in `README.md`

## 7. Integration

- [ ] 7.1 Run a full flow in a temporary root (new, start, pause, resume, done, log, stats, next, mv, rm, then the history of the deleted kata) in `tests/test_end_to_end.py`, plus one attempt started in the CLI and finished through the web app, and verify `make qa` passes

## Workflow follow-up

- Archive the change once the implementation PR is merged, so the five specs land in `openspec/specs/`.
