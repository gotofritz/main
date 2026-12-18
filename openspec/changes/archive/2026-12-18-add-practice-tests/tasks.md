# Tasks

## 1. Tests in the workspace

- [x] 1.1 `Ctx.run_tests` and `sessions.run_tests`; verify "Run the tests" in `tests/services/test_sessions.py` with a fake runner
- [x] 1.2 `advance` and `done` refuse on failing tests, `--force`, `wrong` exempt; verify "Green before moving on"
- [x] 1.3 `miyagi test`, `--force` on the CLI, the runner wired into the web app; verify in `tests/test_cli.py`

## 2. Rename

- [x] 2.1 `check` → `source-check`, `verify` → `source-verify` in the CLI, tests, guide, README and `add-prompt-scaffolding`'s specs

## 3. Docs

- [x] 3.1 User guide Practise section and command table; README; AGENTS.md invariant
- [x] 3.2 `make qa` passes and the change validates
