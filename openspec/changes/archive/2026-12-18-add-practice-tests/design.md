# Design

## Context

The test command is the one `start` prints (`prompt_test_command`), so a
Python kata's PEP 723 dependencies come along.

## Decisions

### The runner is injected through `Ctx`

`Ctx.run_tests(command, folder) -> exit status`; the default runs it through
the shell in the workspace with output on the terminal. Tests pass a fake,
so no test suite runs the practiser's tests for real.

### Pass means exit status 0

Whatever the test runner says. pytest's "no tests collected" (5) is a
failure: a prompt with tests that find nothing has a problem worth seeing.

### `wrong` needs no green

Finishing as `wrong` says the tests did not pass; requiring them to would
make the outcome unreachable.

### No test command, no check

A kata without one never blocks `advance` or `done`.
