# Spec Delta

## Purpose

Holds the user's katas as a tree of skillsets, katas and artefacts on disk,
with each kata's metadata kept alongside in one local database, and lets the
user create, find, change and remove katas without the two drifting apart.

## ADDED Requirements

### Requirement: Kata root location
The system SHALL keep every kata under one root folder. The root SHALL be, in order of precedence, the `--root` option, the `MIYAGI_ROOT` environment variable, or `~/katas`. The system SHALL create the root and its database on first use.

#### Scenario: Default root
- **WHEN** the user runs any command with neither `--root` nor `MIYAGI_ROOT` set
- **THEN** the system uses `~/katas` as the root

#### Scenario: Option wins over environment
- **WHEN** `MIYAGI_ROOT` is `/tmp/a` and the user passes `--root /tmp/b`
- **THEN** the system uses `/tmp/b`

#### Scenario: First use
- **WHEN** the root folder does not exist and the user creates a kata
- **THEN** the system creates the root, its database and the kata

### Requirement: Tree layout
The system SHALL lay katas out as `<root>/<skillset>/<kata>/`, where every file and folder inside a kata folder is an artefact of that kata. A kata SHALL be addressed as `<skillset>/<kata>`. The database SHALL live in `<root>/.miyagi/`, which is never a skillset.

#### Scenario: Kata address
- **WHEN** the user creates kata `fizzbuzz` in skillset `python`
- **THEN** its folder is `<root>/python/fizzbuzz/` and it is addressed as `python/fizzbuzz`

#### Scenario: Artefacts are left alone
- **WHEN** the user adds `solution.py` and `test_solution.py` to a kata folder with their own tools
- **THEN** the system lists them as the kata's artefacts and never changes them

### Requirement: Names
Skillset and kata names SHALL be lower-case kebab-case (`[a-z0-9]+(-[a-z0-9]+)*`). The system SHALL refuse any other name and say what is allowed.

#### Scenario: Invalid name
- **WHEN** the user creates kata `python/Fizz Buzz`
- **THEN** the system refuses, writes nothing, and explains the naming rule

### Requirement: Create a kata
Creating a kata SHALL make its folder, write a seed `README.md` holding its title and description, and record its metadata, creating the skillset folder if needed. The title SHALL default to the kata name. Creation SHALL be all or nothing.

#### Scenario: Create with title and description
- **WHEN** the user runs `miyagi new python/fizzbuzz --title "FizzBuzz" --description "Classic warm-up"`
- **THEN** `<root>/python/fizzbuzz/README.md` exists with that title and description, and the kata's metadata records them with its creation time

#### Scenario: Kata already exists
- **WHEN** the user creates a kata whose address is already in the catalogue
- **THEN** the system refuses and changes nothing

#### Scenario: Folder exists without metadata
- **WHEN** the user creates `python/fizzbuzz` and the folder already exists but has no metadata
- **THEN** the system records the metadata, keeps the folder's existing files, and writes `README.md` only if there is none

### Requirement: List katas
The system SHALL list katas as a tree grouped by skillset, each with its title, number of finished attempts, last practised date and last outcome. The list SHALL be filterable by skillset.

#### Scenario: List everything
- **WHEN** the user runs `miyagi list`
- **THEN** the system shows every skillset with its katas beneath it, with their practice summary

#### Scenario: List one skillset
- **WHEN** the user runs `miyagi list python`
- **THEN** only katas in skillset `python` are shown

#### Scenario: Never practised
- **WHEN** a kata has no finished attempts
- **THEN** its entry shows it as never practised

### Requirement: Show a kata
The system SHALL show one kata's metadata, folder path, artefacts and practice summary.

#### Scenario: Show
- **WHEN** the user runs `miyagi show python/fizzbuzz`
- **THEN** the system shows its title, description, creation time, folder path, the files in its folder, and its practice summary

#### Scenario: Unknown kata
- **WHEN** the user names a kata that is not in the catalogue
- **THEN** the system says so and exits with a non-zero status

### Requirement: Edit a kata
The system SHALL let the user change a kata's title and description. It SHALL NOT rewrite `README.md` after creation.

#### Scenario: Edit title
- **WHEN** the user runs `miyagi edit python/fizzbuzz --title "FizzBuzz, strict"`
- **THEN** the metadata holds the new title and the kata's history is unchanged

### Requirement: Move or rename a kata
The system SHALL move a kata to a new address, in the same or another skillset, moving its folder and keeping its metadata and history. It SHALL refuse if the target address is taken.

#### Scenario: Move to another skillset
- **WHEN** the user runs `miyagi mv python/fizzbuzz rust/fizzbuzz`
- **THEN** the folder is now `<root>/rust/fizzbuzz/`, and `miyagi show rust/fizzbuzz` shows the same history as before

#### Scenario: Target taken
- **WHEN** the target address already holds a kata or a folder
- **THEN** the system refuses and moves nothing

### Requirement: Delete a kata
Deleting a kata SHALL remove it from the catalogue and delete its folder with every artefact in it, after the user confirms. Its practice history SHALL be kept, attached to the deleted kata and its last address. A `--yes` option SHALL skip the confirmation; `--keep-files` SHALL leave the folder on disk.

#### Scenario: Delete with confirmation
- **WHEN** the user runs `miyagi rm python/fizzbuzz` and confirms
- **THEN** the kata is no longer listed, its folder is gone, and `miyagi log` still shows its entries marked as belonging to the deleted `python/fizzbuzz`

#### Scenario: Declined confirmation
- **WHEN** the user answers no to the confirmation
- **THEN** nothing is deleted

#### Scenario: Keep files
- **WHEN** the user runs `miyagi rm python/fizzbuzz --yes --keep-files`
- **THEN** the kata is no longer listed and the folder stays, shown as untracked

#### Scenario: Address reused
- **WHEN** the user creates a new `python/fizzbuzz` after deleting the old one
- **THEN** the new kata starts with no history, and the old kata's entries stay with the deleted one

### Requirement: Folders and metadata stay consistent
The system SHALL report, without changing anything, kata folders that have no metadata and metadata whose folder is missing. `miyagi list` SHALL mark both. Adopting an untracked folder SHALL be done by creating a kata at its address.

#### Scenario: Untracked folder
- **WHEN** the user made `<root>/go/two-sum/` by hand
- **THEN** `miyagi list` shows `go/two-sum` marked as untracked

#### Scenario: Missing folder
- **WHEN** the folder of a kata in the catalogue was deleted outside miyagi
- **THEN** `miyagi list` shows the kata marked as missing its folder, and its history is kept
