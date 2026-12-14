# Proposal

## Why

Practising katas across many skill areas only works if it is easy to see what
exists, what was practised when, and how it went. Today miyagi is an empty
package: katas live as loose folders, and any history lives in the user's head
or in a state file that grows unwieldy. miyagi needs to become the place that
holds the kata tree and the practice record, while leaving the actual practice
to whatever editor, shell or environment the user prefers.

## What Changes

- A **kata tree** on disk, `<root>/<skillset>/<kata>/<artefacts…>`, with the
  kata as the unit of work. The root is chosen by the user and defaults to
  `~/katas`.
- **Create, list, show, edit, move and delete** katas from a `miyagi`
  command-line tool. Creating a kata makes its folder with a seed README and
  records its metadata; deleting it removes both.
- **Metadata in a single local SQLite database** under the root, never in the
  kata folders.
- **Timed practice attempts**: start an attempt on a kata, pause and resume
  it any number of times, then finish it with an outcome of `easy`, `normal`,
  `hard` or `wrong`. Only time spent unpaused counts towards its duration.
- **A practice log**: every finished attempt is kept, can be added after the
  fact, can be corrected or deleted, and is summarised per kata and per
  skillset (count, last practised, last outcome, typical duration).
- miyagi **never runs a kata**. Verifying a kata by running its tests from
  miyagi is a later change; this one only leaves room for it (an outcome
  records who reported it).
- No login, no users, no network: one person, one machine, trusted.

## Capabilities

### New Capabilities

- `kata-catalogue`: the kata tree on disk, where its root is, naming rules,
  and creating, listing, showing, editing, moving and deleting katas, keeping
  folders and metadata consistent.
- `practice-sessions`: the life of one practice attempt: start, pause, resume,
  finish with an outcome, or abandon; how its duration is measured.
- `practice-log`: the record of finished attempts: adding one after the fact,
  correcting or deleting one, and the history and summaries read from it.

### Modified Capabilities

None: there are no existing specs.

## Impact

- New code under `src/miyagi/` (storage, domain, CLI) with tests under
  `tests/`, and a `miyagi` console script in `pyproject.toml`.
- No new runtime dependencies: SQLite and argument parsing come from the
  standard library.
- `README.md` gains a usage section once the CLI exists.
- Creates files only under the user's chosen kata root.
