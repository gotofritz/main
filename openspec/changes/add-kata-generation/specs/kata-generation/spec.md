# Spec Delta

## Purpose

Turns material the user wants to learn from, such as articles, documentation
or free text, into draft katas in the instance's own format, which the user
reviews, verifies and accepts before practising them.

## ADDED Requirements

### Requirement: Sources
`miyagi generate --from <source>` SHALL accept a path to a text or Markdown file, `-` for stdin, or an `http(s)` URL of a web page, whose readable text (not navigation or ads) is extracted. Any other source SHALL be refused with the list of kinds supported.

#### Scenario: Web page
- **WHEN** the user runs `miyagi generate --from https://example.com/post --into python/closures --language python`
- **THEN** the page's article text is what the provider receives

#### Scenario: Unsupported source
- **WHEN** the user gives a video URL
- **THEN** the system refuses, lists the supported kinds, and calls no provider

### Requirement: Generate a draft kata
Generation SHALL send the source text, the target address and language, and the reference katas to the `generate` provider, and write the answer as a kata at that address: `kata.toml` (with `draft = true`, the source and the model used) and steps, each with `PROMPT.md`, tests and a `.reference/` implementation. `--steps <n>` SHALL ask for that many steps.

#### Scenario: Generated kata
- **WHEN** generation succeeds for `python/closures`
- **THEN** `katas/python/closures/` holds a draft kata whose every step has a prompt, tests and a reference, and `miyagi check` passes on it

#### Scenario: Address taken
- **WHEN** the target address already holds a kata
- **THEN** the system refuses before calling the provider

#### Scenario: Unusable answer
- **WHEN** the provider's answer cannot be turned into a valid kata
- **THEN** the system writes nothing, says why, and keeps the raw answer in `.miyagi/failed/` for inspection

### Requirement: Drafts stay out of practice
A draft kata SHALL be listed separately by `list` and shown as a draft, and SHALL NOT be started, scheduled or offered by `next`. `miyagi accept <kata>` SHALL clear the draft mark.

#### Scenario: Draft not offered
- **WHEN** `python/closures` is a draft
- **THEN** `miyagi next` does not list it and `miyagi start python/closures` refuses, suggesting `accept`

#### Scenario: Accept
- **WHEN** the user runs `miyagi accept python/closures`
- **THEN** it is an ordinary kata, never practised and due now

### Requirement: Reference katas
The user SHALL mark a kata as an example with `example = true` in its `kata.toml` or `miyagi example add|rm <kata>`. Generation SHALL send up to three examples, preferring those in the target skillset, then the same language; with none, it SHALL use a built-in example.

#### Scenario: Examples chosen
- **WHEN** the instance has examples in `python` and in `go` and the target is `python/closures`
- **THEN** the `python` examples are sent first

### Requirement: Translate a kata
`miyagi translate <kata> --into <address> --language <lang>` SHALL ask the `generate` provider for the same kata, step for step, in another language, written as a draft at the new address with its source set to the original kata.

#### Scenario: Translate
- **WHEN** the user translates `python/two-sum` into `go/two-sum` with language `go`
- **THEN** `go/two-sum` is a draft with the same number of steps and its source names `python/two-sum`

### Requirement: Verify references
`miyagi verify <kata>` SHALL, for each prompt of each step in order, copy the starter files, the tests and the reference implementation of that and earlier prompts into a scratch folder, run the kata's test command there, and report pass or fail per prompt (a step of one prompt reports as the step). It SHALL never touch the workspace or the history.

#### Scenario: All pass
- **WHEN** every step's reference passes its tests
- **THEN** the system reports each step as passing and exits 0

#### Scenario: A step fails
- **WHEN** step 2's reference fails its tests
- **THEN** the system reports step 2 as failing with the test output and exits non-zero

#### Scenario: A step made of prompts
- **WHEN** a step has the prompts `pool` and `local`
- **THEN** each is verified on top of the references before it and reported as `<step>/pool` and `<step>/local`
