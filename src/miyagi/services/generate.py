"""Generating and translating draft katas with the `generate` provider.

The provider answers with JSON (`ANSWER_SCHEMA`). The answer is validated,
written to a staging folder, checked like any kata, and only then moved into
`katas/`. An answer that fails is sent back once with its problems; if the
second fails too, both are kept in `.miyagi/failed/` and nothing is written.
"""

import json
import shutil
import uuid
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from miyagi import MiyagiError
from miyagi.instance import (
    REFERENCE,
    Kata,
    Prompt,
    Step,
    load_kata,
    parse_address,
    write_kata_toml,
)
from miyagi.llm.provider import Message, Provider, UnusableAnswerError
from miyagi.services import Ctx

if TYPE_CHECKING:  # importing the sources package loads the web page reader
    from miyagi.sources.text import SourceText

PROMPTS = Path(__file__).parent.parent / "prompts"
PROMPT_VERSIONS = {"generate": "generate-v1", "translate": "translate-v1"}
MAX_EXAMPLES = 3
ATTEMPTS = 2
ROLES = ("starter", "test", "reference")

_FILE = {
    "type": "object",
    "properties": {
        "path": {"type": "string"},
        "role": {"type": "string", "enum": list(ROLES)},
        "contents": {"type": "string"},
    },
    "required": ["path", "role", "contents"],
    "additionalProperties": False,
}
_STEP = {
    "type": "object",
    "properties": {
        "slug": {"type": "string"},
        "prompt": {"type": "string"},
        "files": {"type": "array", "items": _FILE},
    },
    "required": ["slug", "prompt", "files"],
    "additionalProperties": False,
}
ANSWER_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "description": {"type": "string"},
        "test_command": {"type": "string"},
        "steps": {"type": "array", "items": _STEP},
    },
    "required": ["title", "description", "test_command", "steps"],
    "additionalProperties": False,
}


def generate(
    ctx: Ctx,
    *,
    provider: Provider,
    source: SourceText,
    address: str,
    language: str,
    steps: int | None = None,
) -> Kata:
    """A draft kata at `address`, made from `source`."""
    ensure_free(ctx, address)
    skillset, _ = parse_address(address)
    examples = [as_example(k) for k in choose_examples(ctx, skillset=skillset, language=language)]
    if not examples:
        examples = [json.loads((PROMPTS / "example.json").read_text())]
    count = (
        f"exactly {steps} steps" if steps else "as many steps as the material needs, usually 2 to 5"
    )
    request = (
        f"Write a kata for {address}, language: {language}, with {count}.\n\n"
        "Examples of katas in this format, to match in size and style, not in subject "
        "(examples from the instance are shown without their reference solutions or roles):\n\n"
        f"{json.dumps(examples, indent=2)}\n\n"
        f'The material, "{source.title}" ({source.origin}):\n\n{source.text}\n'
    )
    return _ask(
        ctx,
        provider=provider,
        job="generate",
        request=request,
        address=address,
        language=language,
        steps=steps,
        source=source.origin,
    )


def translate(ctx: Ctx, *, provider: Provider, original: str, address: str, language: str) -> Kata:
    """A draft of the kata at `original`, in another language, at `address`."""
    kata = ctx.kata(original)
    ensure_free(ctx, address)
    request = (
        f"Translate this kata into language: {language}, for {address}, with exactly "
        f"{len(kata.steps)} steps and the same slugs. The kata, without its reference "
        f"solutions:\n\n{json.dumps(as_example(kata), indent=2)}\n"
    )
    return _ask(
        ctx,
        provider=provider,
        job="translate",
        request=request,
        address=address,
        language=language,
        steps=len(kata.steps),
        source=kata.address,
    )


def ensure_free(ctx: Ctx, address: str) -> None:
    """Refuse an address that already holds a kata folder."""
    skillset, name = parse_address(address)
    if (ctx.instance.katas_dir / skillset / name).exists():
        raise MiyagiError(f"{skillset}/{name} exists; choose another address")


def choose_examples(ctx: Ctx, *, skillset: str, language: str) -> list[Kata]:
    """Up to three example katas: the target skillset first, then the same language."""
    examples = [k for k in ctx.katas() if k.example and not k.draft]
    examples.sort(key=lambda k: (k.skillset != skillset, k.language != language, k.address))
    return examples[:MAX_EXAMPLES]


def as_example(kata: Kata) -> dict[str, object]:
    """A kata as the provider sees it: prompts and files, never the reference."""
    return {
        "title": kata.title,
        "description": kata.description,
        "language": kata.language,
        "test_command": kata.test_command,
        "steps": [_step_example(step) for step in kata.steps],
    }


def _step_example(step: Step) -> dict[str, object]:
    if len(step.prompts) == 1:
        return {"slug": step.slug, **_prompt_example(step.prompts[0])}
    return {
        "slug": step.slug,
        "files": _file_examples(step.path, step.starter_files()),
        "prompts": [{"slug": prompt.slug, **_prompt_example(prompt)} for prompt in step.prompts],
    }


def _prompt_example(prompt: Prompt) -> dict[str, object]:
    names = [name for name in prompt.files() if name != "PROMPT.md"]
    return {"prompt": prompt.text, "files": _file_examples(prompt.path, names)}


def _file_examples(folder: Path, names: list[str]) -> list[dict[str, str]]:
    return [
        {"path": name, "contents": (folder / name).read_text(errors="replace")} for name in names
    ]


def validate(answer: object, *, steps: int | None) -> list[str]:
    """What is wrong with an answer, before it is written."""
    if not isinstance(answer, dict):
        return ["the answer is not a JSON object"]
    problems = [
        f"{key} must be a non-empty string"
        for key in ("title", "test_command")
        if not isinstance(answer.get(key), str) or not answer[key].strip()
    ]
    if not isinstance(answer.get("description", ""), str):
        problems.append("description must be a string")
    found = answer.get("steps")
    if not isinstance(found, list) or not found:
        return [*problems, "the kata needs at least one step"]
    if steps is not None and len(found) != steps:
        problems.append(f"asked for {steps} steps, got {len(found)}")
    slugs: set[str] = set()
    for n, item in enumerate(found, start=1):
        problems.extend(_step_problems(n, item, slugs))
    return problems


def _step_problems(n: int, item: object, slugs: set[str]) -> list[str]:
    if not isinstance(item, dict):
        return [f"step {n} must be an object"]
    slug, prompt, files = item.get("slug"), item.get("prompt"), item.get("files")
    problems = []
    if not isinstance(slug, str) or not slug or "/" in slug or "\\" in slug or slug[0] == ".":
        problems.append(f"step {n}: slug must be a name, like parse-input")
    elif slug in slugs:
        problems.append(f"step {n}: slug {slug} is used twice")
    else:
        slugs.add(slug)
    if not isinstance(prompt, str) or not prompt.strip():
        problems.append(f"step {n}: prompt must be a non-empty string")
    if not isinstance(files, list):
        return [*problems, f"step {n}: files must be a list"]
    seen: set[tuple[bool, str]] = set()
    roles: set[str] = set()
    for file in files:
        problem = _file_problem(file, seen)
        if problem:
            problems.append(f"step {n}: {problem}")
        else:
            roles.add(file["role"])
    problems.extend(
        f"step {n} has no {role} file" for role in ("test", "reference") if role not in roles
    )
    return problems


def _file_problem(file: object, seen: set[tuple[bool, str]]) -> str | None:
    if not isinstance(file, dict):
        return "each file must be an object"
    path, role = file.get("path"), file.get("role")
    if role not in ROLES:
        return f"role must be one of {', '.join(ROLES)}"
    if not isinstance(file.get("contents"), str):
        return "contents must be a string"
    if not isinstance(path, str) or not _safe(path):
        return f"{path!r} must be a relative path with no part starting with ."
    if path == "PROMPT.md":
        return "PROMPT.md is written from the prompt; do not give it as a file"
    key = (role == "reference", path)
    if key in seen:
        return f"{'reference ' if key[0] else ''}{path} twice"
    seen.add(key)
    return None


def _safe(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return (
        bool(parts)
        and "\\" not in path
        and not path.startswith("/")
        and not any(part.startswith(".") for part in parts)
    )


def _ask(
    ctx: Ctx,
    *,
    provider: Provider,
    job: str,
    request: str,
    address: str,
    language: str,
    steps: int | None,
    source: str,
) -> Kata:
    version = PROMPT_VERSIONS[job]
    system = (PROMPTS / f"{version}.md").read_text()
    messages: list[Message] = [{"role": "user", "content": request}]
    generated_by = {"model": provider.model, "prompt_version": version, "source": source}
    attempts: list[dict[str, object]] = []
    for _ in range(ATTEMPTS):
        try:
            answer: object = provider.complete(
                system=system, messages=messages, schema=ANSWER_SCHEMA
            )
            raw = json.dumps(answer, indent=2)
            problems = validate(answer, steps=steps)
            if not problems:
                written = _write(
                    ctx, answer, address=address, language=language, generated_by=generated_by
                )
                if isinstance(written, Kata):
                    return written
                problems = written
        except UnusableAnswerError as error:
            answer, raw, problems = error.raw, error.raw, [str(error)]
        attempts.append({"problems": problems, "answer": answer})
        messages = [
            *messages,
            {"role": "assistant", "content": raw or "(no answer)"},
            {
                "role": "user",
                "content": "That answer could not be used:\n"
                + "".join(f"- {p}\n" for p in problems)
                + "\nAnswer again with the whole kata, fixing these.",
            },
        ]
    kept = _keep_failed(ctx, address=address, provider=provider, job=job, attempts=attempts)
    last = attempts[-1]["problems"]
    assert isinstance(last, list)  # problems are always a list
    more = f" (and {len(last) - 1} more)" if len(last) > 1 else ""
    raise MiyagiError(
        f"the {provider.label} answer could not be turned into a kata: {last[0]}{more}; "
        f"nothing was written, the answers are kept in {kept.relative_to(ctx.instance.root)}"
    )


def _write(
    ctx: Ctx,
    answer: dict[str, object],
    *,
    address: str,
    language: str,
    generated_by: dict[str, str],
) -> Kata | list[str]:
    """The kata, written and checked; or the problems `miyagi check` finds with it."""
    skillset, name = parse_address(address)
    staging_root = ctx.instance.root / ".miyagi" / "generating"
    staging = staging_root / skillset / name
    shutil.rmtree(staging_root, ignore_errors=True)
    try:
        staging.mkdir(parents=True)
        write_kata_toml(
            staging,
            kata_id=str(uuid.uuid4()),
            title=str(answer["title"]),
            description=str(answer.get("description", "")),
            language=language,
            test_command=str(answer["test_command"]),
            draft=True,
            generated_by=generated_by,
        )
        steps = answer["steps"]
        assert isinstance(steps, list)  # validated
        for n, item in enumerate(steps, start=1):
            folder = staging / "steps" / f"{n:02d}-{item['slug']}"
            folder.mkdir(parents=True)
            (folder / "PROMPT.md").write_text(item["prompt"])
            for file in item["files"]:
                target = folder / (REFERENCE if file["role"] == "reference" else "") / file["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(file["contents"])
        _, problems = load_kata(staging)
        if problems:
            return [f"{p.path.relative_to(staging)}: {p.message}" for p in problems]
        destination = ctx.instance.katas_dir / skillset / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        staging.rename(destination)
    finally:
        shutil.rmtree(staging_root, ignore_errors=True)
    return ctx.kata(address)


def _keep_failed(
    ctx: Ctx, *, address: str, provider: Provider, job: str, attempts: list[dict[str, object]]
) -> Path:
    skillset, name = parse_address(address)
    folder = ctx.instance.root / ".miyagi" / "failed"
    folder.mkdir(exist_ok=True)
    stamp = ctx.clock.now().strftime("%Y%m%dT%H%M%SZ")
    path = folder / f"{stamp}-{skillset}-{name}.json"
    path.write_text(
        json.dumps(
            {
                "address": address,
                "provider": provider.label,
                "prompt_version": PROMPT_VERSIONS[job],
                "attempts": attempts,
            },
            indent=2,
        )
    )
    return path
