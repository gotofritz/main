# Spec Delta

## Purpose

Helps the author build a kata prompt by prompt: miyagi makes the folders and
placeholders, the author writes the reference solution and rough notes, and
an LLM turns those into tests, stubs and a finished prompt that miyagi checks
against the solution.

## ADDED Requirements

### Requirement: Add a prompt
`miyagi prompt add <kata> <step> <slug>` SHALL create `prompts/NN-<slug>/` in the step, after its last prompt or at `--at <position>` (renumbering the others), holding a placeholder `PROMPT.md` and a reference solution in `.reference/`. Run inside a step folder, `<kata>` and `<step>` MAY be left out. The slug SHALL follow the naming rules of `kata-catalogue`.

#### Scenario: Add to a step of prompts
- **WHEN** the user runs `miyagi prompt add python/concurrency 1 thread-local` and step 1 has one prompt, `pool`
- **THEN** `steps/01-threads/prompts/02-thread-local/` holds a `PROMPT.md` with a heading and an empty bullet list, and `.reference/` holds a copy of `pool`'s reference

#### Scenario: The first prompt of a kata
- **WHEN** the user adds the first prompt of a Python kata
- **THEN** its folder holds `solution.py` and `.reference/solution.py`, each with a placeholder comment

#### Scenario: A language miyagi does not know
- **WHEN** the kata's language is `cobol`
- **THEN** the placeholders are `solution.txt` and `.reference/solution.txt`

#### Scenario: From inside the step
- **WHEN** the user runs `miyagi prompt add workers` inside `katas/python/concurrency/steps/01-threads/`
- **THEN** the prompt is added to that step

#### Scenario: A step with a single PROMPT.md
- **WHEN** the user adds a prompt `mod` to step `02-evaluate`, which holds `PROMPT.md` and `test_evaluate.py`
- **THEN** those files, `.reference/` included, move to `prompts/01-evaluate/`, and `prompts/02-mod/` is added

### Requirement: Placeholders for first and later prompts
The first prompt of a kata SHALL get a placeholder reference and a placeholder implementation file for the practiser, both named for the kata's language. A later prompt SHALL get a copy of the previous prompt's reference to extend (without its `NOTES.md`), and no implementation file; it counts as a placeholder while it still equals that copy.

#### Scenario: Later prompt
- **WHEN** a step's second prompt is added
- **THEN** its `.reference/` equals the first prompt's and it holds no implementation file

### Requirement: Complete a prompt
`miyagi prompt complete <kata> <step> <prompt>` (or `<prompt>` alone inside a step folder) SHALL ask the `complete` provider for test files, a finished `PROMPT.md` and an implementation file derived from each reference file, and SHALL save the rough notes as `.reference/NOTES.md` (once; a later run reads its notes from there), write the returned files into the prompt folder, overwriting files of the same name, and report what it wrote. It SHALL never write outside the prompt folder.

#### Scenario: Complete
- **WHEN** prompt 2 holds a written reference solution and a rough `PROMPT.md` of bullet points, and the user runs `miyagi prompt complete 2` inside the step
- **THEN** the prompt folder holds new tests, a finished `PROMPT.md` and an implementation file, `.reference/NOTES.md` holds the bullet points, and the system lists the files it wrote

#### Scenario: Run again
- **WHEN** the user runs `miyagi prompt complete 2` a second time
- **THEN** the provider gets the notes from `.reference/NOTES.md`, not the finished `PROMPT.md`

#### Scenario: Placeholders left
- **WHEN** the prompt's reference solution or its `PROMPT.md` is still the placeholder
- **THEN** the system says which, calls no provider, and changes nothing

### Requirement: Implementation files
An implementation file SHALL have the same path as its reference file and keep its structure: every function, class and method the reference defines, with the same signature, a body that does nothing (`pass` in Python), and a comment or docstring saying what it is meant to achieve, without saying how.

#### Scenario: Stubs from the reference
- **WHEN** `.reference/solution.py` defines `fetch(url: str) -> bytes` and `fetch_all(urls: list[str]) -> list[bytes]`
- **THEN** `solution.py` defines both with the same signatures, a `pass` body and a docstring each, and no line of their implementation

### Requirement: The practiser's work is never overwritten
A file reaches the practiser's workspace when a prompt folder or a step's starters hold it outside `.reference/`. When an earlier prompt or starter in the kata already holds a file at an implementation file's path, the system SHALL NOT write that implementation file, since advancing would overwrite the practiser's work; the signatures of what this prompt adds SHALL go into the finished `PROMPT.md` instead.

#### Scenario: A file the practiser already has
- **WHEN** prompt 1's folder holds `solution.py` and prompt 2's reference adds `fetch_all` to `solution.py`
- **THEN** prompt 2 gets no `solution.py`, and its `PROMPT.md` shows the signature of `fetch_all`

#### Scenario: A new file in a later prompt
- **WHEN** prompt 2's reference adds `workers.py`, which no earlier prompt holds
- **THEN** prompt 2 gets a `workers.py` stub

### Requirement: What the provider sees
A completion request SHALL hold the kata's title, language and test command; the step's starter files; the `PROMPT.md` and tests of every earlier prompt in the kata; the references of this and earlier prompts; and this prompt's rough notes. It SHALL hold nothing from `work/` or the practice history.

#### Scenario: Earlier prompts as context
- **WHEN** the user completes prompt 2 of a step
- **THEN** the request holds prompt 1's `PROMPT.md`, tests and reference, and prompt 2's notes and reference

### Requirement: Completed prompts are checked
After writing, the system SHALL verify the prompt as `miyagi verify` does, and SHALL also run its tests with the prompt's implementation files instead of its reference (earlier prompts' references in place). It SHALL report a failure with the test output, and SHALL warn when the tests pass without the reference, since they then check nothing new. When the tests fail with the reference, it SHALL ask the provider once more with the failure output before reporting.

#### Scenario: Tests pass only with the solution
- **WHEN** the returned tests pass with the reference and fail with the implementation files
- **THEN** the system reports the prompt as complete

#### Scenario: Tests that check nothing
- **WHEN** the returned tests also pass with the implementation files
- **THEN** the system keeps the files and warns that the tests do not need the solution

#### Scenario: Tests that fail
- **WHEN** the returned tests fail with the reference, and again after one retry
- **THEN** the system keeps the last files, shows the test output, and exits non-zero

### Requirement: Verify references
`miyagi verify <kata>` SHALL, for each prompt of each step in order, copy the starter files, the tests and the reference implementation of that and earlier prompts into a scratch folder, run the kata's test command there with a timeout, and report pass or fail per prompt (a step of one prompt reports as the step). A prompt without a reference SHALL fail. It SHALL never touch the workspace or the history.

#### Scenario: All pass
- **WHEN** every prompt's reference passes its tests
- **THEN** the system reports each as passing and exits 0

#### Scenario: A prompt fails
- **WHEN** the reference of prompt `local` in step `threads` fails its tests
- **THEN** the system reports `threads/local` as failing with the test output and exits non-zero
