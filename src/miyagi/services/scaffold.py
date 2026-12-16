"""Prompt scaffolding: placeholder prompts, and completing a prompt with an LLM.

The author writes a prompt's reference solution and rough notes; `complete`
asks the `complete` provider for tests, a finished PROMPT.md and stubs of the
reference, writes them, and checks them against the reference.
"""

import json
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from miyagi import MiyagiError
from miyagi.instance import (
    GITKEEP,
    PROMPTS,
    REFERENCE,
    STEP_RE,
    Kata,
    Prompt,
    Step,
    renumber_steps,
    slugify,
)
from miyagi.llm.provider import Message, Provider, UnusableAnswerError
from miyagi.services import Ctx
from miyagi.services.verify import run_prompt

# Extension and line-comment marker per language; anything else is `.txt`.
LANGUAGES = {
    "python": (".py", "#"),
    "rust": (".rs", "//"),
    "go": (".go", "//"),
    "javascript": (".js", "//"),
    "typescript": (".ts", "//"),
    "java": (".java", "//"),
    "kotlin": (".kt", "//"),
    "c": (".c", "//"),
    "cpp": (".cpp", "//"),
    "ruby": (".rb", "#"),
    "bash": (".sh", "#"),
    "sh": (".sh", "#"),
}
PLAIN = (".txt", "#")
NOTES = "NOTES.md"
PEP_723 = "# /// script\n# dependencies = []\n# ///\n\n"
PROMPT_VERSION = "complete-v1"
SYSTEM = Path(__file__).parent.parent / "prompts" / f"{PROMPT_VERSION}.md"
ATTEMPTS = 2
FILES_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {"path": {"type": "string"}, "contents": {"type": "string"}},
        "required": ["path", "contents"],
        "additionalProperties": False,
    },
}
ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "prompt": {"type": "string"},
        "tests": FILES_SCHEMA,
        "implementation": FILES_SCHEMA,
    },
    "required": ["prompt", "tests", "implementation"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class Completed:
    """What `complete` wrote and how the tests did."""

    prompt: Prompt
    written: list[str]
    passed: bool
    """The tests pass with the reference."""
    vacuous: bool
    """The tests pass with the stubs too, so they do not need the solution."""
    output: str
    retried: bool


def placeholder_prompt(slug: str) -> str:
    """The PROMPT.md that `add` writes, for the author to replace with notes."""
    title = slug.replace("-", " ").capitalize()
    return (
        f"# {title}\n\n"
        "<!-- Replace with bullet points: what to build, for `miyagi prompt complete`. -->\n\n"
        "- \n"
    )


def placeholder_code(language: str) -> str:
    """The implementation file that `add` writes."""
    _, marker = LANGUAGES.get(language.lower(), PLAIN)
    return f"{marker} write your solution here\n"


def placeholder_reference(language: str) -> str:
    """The reference file that `add` writes; in Python, runnable with `uv run`."""
    if language.lower() == "python":
        return PEP_723 + placeholder_code(language)
    return placeholder_code(language)


def code_file(slug: str, language: str) -> str:
    """`thread_local.py` for `thread-local` in Python."""
    extension, _ = LANGUAGES.get(language.lower(), PLAIN)
    return slug.replace("-", "_") + extension


def add_prompt(
    ctx: Ctx, address: str, step_index: int, slug: str, *, position: int | None = None
) -> Prompt:
    """Add a prompt with its own placeholders, at the end of the step or at `position`."""
    slug = slugify(slug)
    kata = ctx.kata(address)
    if not 1 <= step_index <= len(kata.steps):
        raise MiyagiError(f"{kata.address} has no step {step_index}")
    step = kata.steps[step_index - 1]
    prompts_dir = step.path / PROMPTS
    if step.single:
        _into_first_prompt(step.path, prompts_dir / f"01-{step.slug}")
    prompts_dir.mkdir(exist_ok=True)
    (step.path / GITKEEP).unlink(missing_ok=True)
    existing = sorted(p for p in prompts_dir.iterdir() if p.is_dir() and STEP_RE.fullmatch(p.name))
    if any(p.name.split("-", 1)[1] == slug for p in existing):
        raise MiyagiError(f"step {step_index} of {kata.address} already has a prompt {slug!r}")
    position = position or len(existing) + 1
    if not 1 <= position <= len(existing) + 1:
        raise MiyagiError(f"position {position} is out of range 1-{len(existing) + 1}")
    created = prompts_dir / f"00-{slug}"
    (created / REFERENCE).mkdir(parents=True)
    (created / "PROMPT.md").write_text(placeholder_prompt(slug))
    name = code_file(slug, kata.language)
    (created / name).write_text(placeholder_code(kata.language))
    (created / REFERENCE / name).write_text(placeholder_reference(kata.language))
    existing.insert(position - 1, created)
    renumber_steps(prompts_dir, existing)
    return ctx.kata(address).steps[step_index - 1].prompts[position - 1]


def _into_first_prompt(step_dir: Path, first: Path) -> None:
    """Move everything in a single-PROMPT.md step into its first prompt folder."""
    first.mkdir(parents=True)
    for entry in sorted(step_dir.iterdir()):
        if entry.name != PROMPTS:
            entry.rename(first / entry.name)


def find_step(ctx: Ctx, cwd: Path) -> tuple[str, int]:
    """The kata address and step number of the step folder `cwd` is in."""
    katas = ctx.instance.katas_dir.resolve()
    for folder in [cwd.resolve(), *cwd.resolve().parents]:
        if folder.parent.name == "steps" and folder.parent.parent.parent.parent == katas:
            kata_dir = folder.parent.parent
            match = STEP_RE.fullmatch(folder.name)
            address = f"{kata_dir.parent.name}/{kata_dir.name}"
            if match:
                steps = [s.path.resolve() for s in ctx.kata(address).steps]
                if folder in steps:
                    return address, steps.index(folder) + 1
    raise MiyagiError("not inside a step folder: give <kata> <step> as well")


def complete_prompt(
    ctx: Ctx,
    address: str,
    step_index: int,
    prompt_index: int,
    *,
    provider: Provider,
    timeout_s: float,
) -> Completed:
    """Ask for tests, a finished PROMPT.md and stubs; write them and check them."""
    kata = ctx.kata(address)
    step, prompt = _locate(kata, step_index, prompt_index)
    kept = prompt.path / REFERENCE / NOTES
    notes = kept.read_text() if kept.exists() else prompt.text
    references = [(name, text) for name, text in prompt.reference_files() if name != NOTES]
    if notes == placeholder_prompt(prompt.slug):
        raise MiyagiError(f"{prompt.path / 'PROMPT.md'}: PROMPT.md is still the placeholder")
    if all(text == placeholder_reference(kata.language) for _, text in references):
        raise MiyagiError(f"{prompt.path / REFERENCE}: the reference is still the placeholder")
    messages: list[Message] = [
        {"role": "user", "content": _request(kata, step, prompt, notes, references)}
    ]
    system = SYSTEM.read_text()
    problems: list[str] = []
    for attempt in range(ATTEMPTS):
        try:
            answer = provider.complete(system=system, messages=messages, schema=ANSWER_SCHEMA)
            raw = json.dumps(answer, indent=2)
            problems = _problems(answer, {name for name, _ in references})
        except UnusableAnswerError as error:
            raw, problems = error.raw, [str(error)]
        if problems:
            feedback = "That answer could not be used:\n" + "".join(f"- {p}\n" for p in problems)
            messages = [*messages, {"role": "assistant", "content": raw}, _user(feedback)]
            continue
        if not kept.exists():
            kept.write_text(notes)
        written = _write(prompt.path, answer)
        current = _reload(ctx, address, step_index, prompt_index)
        result = run_prompt(kata, step, current, timeout_s=timeout_s)
        if result.passed or attempt == ATTEMPTS - 1:
            stubs = run_prompt(kata, step, current, timeout_s=timeout_s, with_reference=False)
            return Completed(
                prompt=current,
                written=written,
                passed=result.passed,
                vacuous=result.passed and stubs.passed,
                output=result.output,
                retried=attempt > 0,
            )
        feedback = (
            "The tests fail with the reference solution. The test run printed:\n\n"
            f"{result.output}\nAnswer again with all three parts, fixing the tests."
        )
        messages = [*messages, {"role": "assistant", "content": raw}, _user(feedback)]
    more = f" (and {len(problems) - 1} more)" if len(problems) > 1 else ""
    raise MiyagiError(
        f"the {provider.label} answer could not be used: {problems[0]}{more}; nothing was written"
    )


def _locate(kata: Kata, step_index: int, prompt_index: int) -> tuple[Step, Prompt]:
    if not 1 <= step_index <= len(kata.steps):
        raise MiyagiError(f"{kata.address} has no step {step_index}")
    step = kata.steps[step_index - 1]
    if not 1 <= prompt_index <= len(step.prompts):
        raise MiyagiError(f"step {step_index} of {kata.address} has no prompt {prompt_index}")
    return step, step.prompts[prompt_index - 1]


def _reload(ctx: Ctx, address: str, step_index: int, prompt_index: int) -> Prompt:
    return ctx.kata(address).steps[step_index - 1].prompts[prompt_index - 1]


def _user(content: str) -> Message:
    return {"role": "user", "content": content}


def _request(
    kata: Kata, step: Step, prompt: Prompt, notes: str, references: list[tuple[str, str]]
) -> str:
    """Everything the provider sees: the kata, earlier prompts, this prompt's notes and solution."""
    parts = [
        (
            f"# Kata: {kata.title}\n\nLanguage: {kata.language or 'unknown'}\n"
            f"Test command, run in the prompt folder: `{kata.test_command}`\n"
        ),
    ]
    starters = step.starter_files()
    if starters:
        parts.append("## Starter files for the whole step\n\n" + _files(step.path, starters))
    for earlier_step in kata.steps[: step.index]:
        for earlier in earlier_step.prompts:
            if earlier.path == prompt.path:
                break
            names = [n for n in earlier.files() if n != "PROMPT.md"]
            parts.append(
                f"## Earlier prompt: step {earlier_step.index} {earlier.slug}\n\n"
                f"PROMPT.md:\n\n{_fence(earlier.text)}\n"
                + _files(earlier.path, names)
                + "".join(
                    f"Reference `{name}`:\n\n{_fence(text)}\n"
                    for name, text in earlier.reference_files()
                    if name != NOTES
                )
            )
    parts.append(f"## This prompt: {prompt.slug}\n\nThe author's notes:\n\n{_fence(notes)}\n")
    parts.extend(f"Reference solution `{name}`:\n\n{_fence(text)}\n" for name, text in references)
    return "\n".join(parts)


def _files(folder: Path, names: list[str]) -> str:
    return "".join(
        f"`{name}`:\n\n{_fence((folder / name).read_text(errors='replace'))}\n" for name in names
    )


def _fence(text: str) -> str:
    return f"~~~~\n{text.rstrip()}\n~~~~\n"


def _problems(answer: object, references: set[str]) -> list[str]:
    """What is wrong with an answer, before anything is written."""
    if not isinstance(answer, dict):
        return ["the answer is not a JSON object"]
    problems = [] if isinstance(answer.get("prompt"), str) else ["prompt must be a string"]
    for key in ("tests", "implementation"):
        files = answer.get(key)
        if not isinstance(files, list) or not all(
            isinstance(f, dict)
            and isinstance(f.get("path"), str)
            and isinstance(f.get("contents"), str)
            for f in files
        ):
            problems.append(f"{key} must be a list of {{path, contents}}")
            continue
        for f in files:
            path = PurePosixPath(f["path"])
            if path.is_absolute() or ".." in path.parts or not path.parts:
                problems.append(f"{f['path']}: paths must stay inside the prompt folder")
            elif path.parts[0] == REFERENCE:
                problems.append(f"{f['path']}: nothing may be written under .reference/")
            elif str(path) == "PROMPT.md":
                problems.append("PROMPT.md goes in `prompt`, not in a file list")
            elif key == "implementation" and str(path) not in references:
                problems.append(f"{f['path']}: no reference file has this path")
            elif key == "tests" and str(path) in references:
                problems.append(f"{f['path']}: a test may not take a reference file's name")
    return problems


def _write(folder: Path, answer: dict[str, object]) -> list[str]:
    """Write PROMPT.md, the tests and the stubs; the names written, in that order."""
    (folder / "PROMPT.md").write_text(str(answer["prompt"]))
    written = ["PROMPT.md"]
    for key in ("tests", "implementation"):
        files = answer[key]
        assert isinstance(files, list)  # checked by _problems
        for f in files:
            target = folder / f["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(f["contents"])
            written.append(f["path"])
    return written
