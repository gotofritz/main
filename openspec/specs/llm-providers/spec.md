# llm-providers Specification

## Purpose

Lets the user choose which language model does each kind of LLM work,
local or in the cloud, and makes every LLM failure a clear message rather
than a crash or a hang.

## Requirements

### Requirement: Provider per job
The instance's settings (`.miyagi/settings.toml`) SHALL name a provider for each job, `complete` and `hint`: its kind (`anthropic` or `openai-compatible`), model, and for `openai-compatible` a base URL. A job with no provider SHALL count as unavailable. `miyagi init` SHALL write a placeholder `.miyagi/settings.toml` showing both jobs, every line commented out, so a new instance has no provider until the user sets one.

#### Scenario: Cloud for completion, local for hints
- **WHEN** settings give `complete` an `anthropic` provider and `hint` an `openai-compatible` provider at `http://127.0.0.1:8080/v1`
- **THEN** completion calls Anthropic and hints call the local server

#### Scenario: Placeholder settings
- **WHEN** the user runs `miyagi init`
- **THEN** `.miyagi/settings.toml` exists with a commented-out example for `complete` and `hint`, and no job has a provider

#### Scenario: Not configured
- **WHEN** the user runs `miyagi prompt complete` and no `complete` provider is set
- **THEN** the system says no provider is configured for `complete`, shows how to set one, and exits non-zero

### Requirement: Credentials stay out of the instance
API keys SHALL be read from environment variables named in the settings (default `ANTHROPIC_API_KEY` for `anthropic`), never written to the instance, the database or any output.

#### Scenario: Missing key
- **WHEN** the `anthropic` provider is chosen and its key variable is unset
- **THEN** the system names the missing variable and makes no request

### Requirement: Failures are reported, never fatal
A provider that is unreachable, times out (default 120 s for `complete`, 20 s for `hint`), refuses the request or returns unusable output SHALL produce a one-line reason and a non-zero exit, and SHALL leave the instance and any active attempt unchanged.

#### Scenario: Local server down
- **WHEN** the provider's base URL refuses connections
- **THEN** the system says the provider at that URL is unreachable and changes nothing

### Requirement: Provider check
`miyagi llm check` SHALL report, for each job, the provider and model chosen and whether a minimal request to it succeeds.

#### Scenario: Check
- **WHEN** the user runs `miyagi llm check` with a working `complete` and an unreachable `hint`
- **THEN** the system shows `complete` as working and `hint` as unreachable, and exits non-zero
