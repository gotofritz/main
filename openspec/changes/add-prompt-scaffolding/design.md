# Design

## Context

Replaces `add-kata-generation`, whose one-shot generation of whole katas from
a source produced katas that were off and took long conversations to fix.
Builds on `add-step-prompts`: a step is a sitting made of ordered prompts,
each with its `PROMPT.md`, tests and `.reference/`. PR 6 implemented
`add-kata-generation`; its provider layer and `source-verify` carry over. See
proposal.md for the why and the two specs for the behaviour.

## Goals / Non-Goals

**Goals:**

- The author writes what matters, the solution and the intent; the LLM does
  the tests and the wording.
- Every LLM result is checked against the author's solution before the author
  reads it.
- Small requests: one prompt at a time, so local models have a chance.

**Non-Goals:**

- Generating katas, steps or solutions from a source (dropped).
- Translating a kata to another language (dropped; may come back as its own
  change).
- `prompt mv` and `prompt rm`: prompts are folders, moved and removed by hand.
- Web UI for authoring: the author works in an editor and a shell.

## Decisions

### `prompt` as a noun with verbs

`miyagi prompt add` and `miyagi prompt complete`, like `miyagi step add`,
rather than `new-prompt` and `complete-prompt`: one help entry, room for
more verbs later. Inside a step folder the kata and step come from the
current directory, since that is where the author is while writing.

### One prompt, one set of files

Each prompt gets its own placeholders, named after its slug
(`thread_local.py` for `thread-local` in Python), so prompts never share a
file and `advance` never copies a prompt's file over one the practiser wrote
for an earlier prompt. A prompt that builds on earlier code is the author's
to set up by hand for now: they copy what they need into its reference.
Alternatives, kept for later: seeding a prompt's reference from the previous
one, or merging stubs into the practiser's existing files.

### Placeholders that cannot be mistaken for work

`PROMPT.md` starts as `# <Slug as title>` followed by a comment line saying to
replace it with bullet points, and an empty `- `; the reference and the
implementation file start as one comment line in the language
(`# write your solution here` for Python).
`complete` recognises both by comparing with what `add` wrote, and refuses to
call a provider while either is unchanged. A small table maps known languages
to an extension and comment marker; anything else gets `.txt`.

### What the provider sees

One request per prompt: the kata's title, language and test command; step
starters; every earlier prompt's `PROMPT.md` and tests, so the style and test
layout stay consistent; the references of this and earlier prompts, so it
knows what already exists and what is new; and the rough notes. The answer is
JSON against a schema: `{prompt: str, tests: [{path, contents}],
implementation: [{path, contents}]}`. Paths must be relative, inside the
prompt folder, and must not be `PROMPT.md` or under `.reference/`; an
implementation path must match a reference file. Anything else is an unusable
answer. The prompt template is a
versioned file in the package (`complete-v1.md`).

### Rough notes are kept in `.reference/NOTES.md`

The finished `PROMPT.md` replaces the rough one, so the notes go where the
practiser never sees them but the author and later runs do. A second
`complete` reads the notes, not its own earlier output, so re-running is
safe. Alternative: rely on git to recover the notes; rejected because an
instance need not be a git repo and re-running would compound.

### Implementation files are stubs of the reference

The practiser's file mirrors the reference: same path, same functions and
signatures, `pass` bodies, and a docstring or comment per function saying
what it should achieve. The model writes it, since the comments need the
notes; miyagi checks that its paths match reference files.

### Check with and without the solution

After writing, the prompt is verified twice in scratch folders: with all
references up to and including this prompt (must pass), and with this
prompt's implementation files in place of its reference (should fail). Passing without the reference
means the tests do not exercise what the prompt asks for: a warning, not an
error, because a prompt that only refactors can legitimately keep the tests
green. Nothing is retried, neither a failure with the reference nor an answer
that cannot be used: with a slow local model a retry doubles a wait of
minutes, and running `complete` again is the author's call. `--verbose`
shows each request and the raw reply instead.

### Reuse from PR 6

Kept: `llm/` (provider protocol, Anthropic via structured output, OpenAI-
compatible over HTTP, settings, fake), `source-verify` (already per prompt), the
placeholder `settings.toml` from `init`, `llm check`. Removed: `sources/`,
`services/generate.py`, its prompts, drafts and the `example` flag, and the
`trafilatura` dependency. The job named `generate` becomes `complete`.

## Risks / Trade-offs

- [Tests that pass for the wrong reason] → the run against the stubs, and the
  author reads the tests before practising.
- [The polished prompt or the stubs give the answer away] → the prompt
  template says not to; the author reviews them; the notes are kept to start
  again.
- [Local models still produce weak tests] → choose the provider per job;
  the check catches failing tests and vacuous ones.
- [Running tests means running code] → only the author's own kata, on their
  request, as `source-verify` already does.

## Migration Plan

None. Katas and settings without a `complete` provider are unaffected.

## Open Questions

- A later change may replace or enrich `prompt add` with an LLM, probably
  through a chat client: the author talks through what the next prompt
  should cover and gets the placeholders, or a first reference, filled in.
  The folder layout and `prompt complete` stay as they are, so it is
  additive.

- Whether `prompt complete` should accept a free-text instruction
  (`--ask "use pytest parametrize"`): additive, later.
