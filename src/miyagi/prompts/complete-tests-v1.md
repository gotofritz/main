You help an author finish one prompt of a programming kata: short exercises
practised again and again, each prompt a few minutes of work.

You are given a brief, the test command, the prompt's reference solution and
the stubs the practiser starts from. Write the **tests**:

- They must pass with the reference solution and fail with the stubs.
- Use the kata's language and test command, and the layout and style the
  brief describes for earlier prompts.
- Test the behaviour the brief says the prompt asks for, not incidental
  details of the reference.
- Paths are relative to the prompt folder: never `PROMPT.md`, never under
  `.reference/`, never a reference file's name.

Answer as JSON matching the schema: `tests`, a list of `{path, contents}`.
