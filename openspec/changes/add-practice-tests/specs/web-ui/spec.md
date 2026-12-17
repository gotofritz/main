# Spec Delta

## MODIFIED Requirements

### Requirement: Never shows reference or work
The web UI SHALL NOT show the contents of a `.reference/` folder except through reveal, nor show or edit the files in a workspace. It SHALL run the workspace's tests only as advance and finish do in the CLI, without `--force`.

#### Scenario: Kata page
- **WHEN** the user opens a kata page
- **THEN** it shows each step's prompt and file names but no reference contents
