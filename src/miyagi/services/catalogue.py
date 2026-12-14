"""Katas and their steps: create, check, list, show, move and delete."""

import shutil
import uuid
from dataclasses import dataclass

from miyagi import MiyagiError, store
from miyagi.instance import (
    Kata,
    Problem,
    Step,
    load_katas,
    parse_address,
    renumber_steps,
    set_flag,
    validate_name,
    write_kata_toml,
)
from miyagi.services import Ctx, log, schedule, sessions


@dataclass(frozen=True)
class KataView:
    """A kata with its practice summary, schedule and any run in progress."""

    kata: Kata
    summary: log.Summary
    schedule: schedule.Schedule
    progress: sessions.Progress | None


def new_kata(
    ctx: Ctx,
    address: str,
    *,
    title: str | None = None,
    description: str = "",
    language: str = "",
    test_command: str = "",
) -> Kata:
    """Write `kata.toml` with a new id and a first step `01-start`."""
    skillset, name = parse_address(address)
    path = ctx.instance.katas_dir / skillset / name
    if path.exists():
        raise MiyagiError(f"{skillset}/{name} exists")
    step = path / "steps" / "01-start"
    step.mkdir(parents=True)
    write_kata_toml(
        path,
        kata_id=str(uuid.uuid4()),
        title=title or name,
        description=description,
        language=language,
        test_command=test_command,
    )
    (step / "PROMPT.md").write_text(f"# {title or name}\n\n{description}\n")
    return ctx.kata(address)


def _check_position(kata: Kata, position: int, *, most: int) -> None:
    if not 1 <= position <= most:
        raise MiyagiError(f"{kata.address} has no position {position}: use 1 to {most}")


def add_step(ctx: Ctx, address: str, slug: str, *, position: int | None = None) -> Step:
    """Add a step at the end or at `position`, renumbering the others."""
    validate_name(slug)
    kata = ctx.kata(address)
    position = position or len(kata.steps) + 1
    _check_position(kata, position, most=len(kata.steps) + 1)
    steps_dir = kata.path / "steps"
    created = steps_dir / f"00-{slug}"
    created.mkdir()
    (created / "PROMPT.md").write_text(f"# {slug}\n")
    ordered = [s.path for s in kata.steps]
    ordered.insert(position - 1, created)
    renumber_steps(steps_dir, ordered)
    return ctx.kata(address).steps[position - 1]


def move_step(ctx: Ctx, address: str, *, from_position: int, to_position: int) -> None:
    """Move a step to another position, renumbering the others."""
    kata = ctx.kata(address)
    _check_position(kata, from_position, most=len(kata.steps))
    _check_position(kata, to_position, most=len(kata.steps))
    ordered = [s.path for s in kata.steps]
    ordered.insert(to_position - 1, ordered.pop(from_position - 1))
    renumber_steps(kata.path / "steps", ordered)


def remove_step(ctx: Ctx, address: str, position: int) -> None:
    """Remove a step; a kata keeps at least one."""
    kata = ctx.kata(address)
    _check_position(kata, position, most=len(kata.steps))
    if len(kata.steps) == 1:
        raise MiyagiError(f"{kata.address} needs at least one step: cannot remove the last step")
    shutil.rmtree(kata.steps[position - 1].path)
    renumber_steps(kata.path / "steps", [s.path for s in kata.steps if s.index != position])


def check(ctx: Ctx) -> list[Problem]:
    """Every problem with the definitions."""
    return load_katas(ctx.instance)[1]


def accept(ctx: Ctx, address: str) -> Kata:
    """Clear a draft's mark: it becomes an ordinary kata, never practised."""
    kata = ctx.kata(address)
    if not kata.draft:
        raise MiyagiError(f"{kata.address} is not a draft")
    set_flag(kata.path, "draft", value=False)
    return ctx.kata(address)


def set_example(ctx: Ctx, address: str, *, example: bool) -> Kata:
    """Mark a kata as an example for generation, or unmark it."""
    kata = ctx.kata(address)
    set_flag(kata.path, "example", value=example)
    return ctx.kata(address)


def move_kata(ctx: Ctx, source: str, target: str) -> Kata:
    """Move a kata's definition and workspace; its history follows its id."""
    kata = ctx.kata(source)
    skillset, name = parse_address(target)
    destination = ctx.instance.katas_dir / skillset / name
    if destination.exists():
        raise MiyagiError(f"{skillset}/{name} exists")
    destination.parent.mkdir(parents=True, exist_ok=True)
    kata.path.rename(destination)
    work = sessions.workspace(ctx, kata)
    if work.exists():
        (ctx.instance.work_dir / skillset).mkdir(parents=True, exist_ok=True)
        work.rename(ctx.instance.work_dir / skillset / name)
    return ctx.kata(target)


def remove_kata(ctx: Ctx, address: str) -> None:
    """Delete a kata's definition, workspace and run in progress; keep its history."""
    kata = ctx.kata(address)
    with ctx.conn:
        ctx.conn.execute("DELETE FROM run WHERE kata_id = ? AND finished_at IS NULL", (kata.id,))
    shutil.rmtree(kata.path)
    shutil.rmtree(sessions.workspace(ctx, kata), ignore_errors=True)
    store.mark_deleted(ctx.conn, kata_id=kata.id, now=ctx.now_text())


def overview(ctx: Ctx, skillset: str | None = None) -> list[KataView]:
    """Every valid kata, by address, with summary, schedule and progress."""
    if skillset:
        validate_name(skillset)
    katas = [k for k in ctx.katas() if skillset in (None, k.skillset)]
    by_kata: dict[str, list[log.RunRecord]] = {}
    for record in log.runs(ctx):
        by_kata.setdefault(record.kata_id, []).append(record)
    progress = sessions.in_progress(ctx)
    return [
        KataView(
            kata=kata,
            summary=log.summarise(by_kata.get(kata.id, [])),
            schedule=schedule.schedule_of(by_kata.get(kata.id, [])),
            progress=progress.get(kata.id),
        )
        for kata in katas
    ]


def kata_view(ctx: Ctx, address: str) -> KataView:
    """One kata's view."""
    kata = ctx.kata(address)
    records = log.runs(ctx, where="run.kata_id = ?", params=(kata.id,))
    return KataView(
        kata=kata,
        summary=log.summarise(records),
        schedule=schedule.schedule_of(records),
        progress=sessions.in_progress(ctx).get(kata.id),
    )
