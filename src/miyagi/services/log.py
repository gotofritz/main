"""The practice log: completed runs and their step results.

A run's outcome (its worst step) and duration (the sum of its steps) are
derived, never stored, so correcting a step corrects the run.
"""

import statistics
from dataclasses import dataclass
from datetime import datetime, timedelta

from miyagi import MiyagiError
from miyagi.clock import from_text, to_text
from miyagi.instance import validate_name
from miyagi.services import OUTCOMES, Ctx, check_outcome, sessions, worst

MANUAL_STEP = "whole-kata"


@dataclass(frozen=True)
class StepResult:
    run_id: int
    step_index: int
    step_slug: str
    outcome: str
    duration_s: int
    note: str
    revealed: bool
    reported_by: str
    finished_at: datetime
    prompt_index: int
    prompt_count: int

    @property
    def id(self) -> str:
        """`<run>.<step>`, as shown in the history."""
        return f"{self.run_id}.{self.step_index}"

    @property
    def prompts(self) -> str | None:
        """`i/m prompts` when the step stopped before its last prompt, else None."""
        if self.prompt_index >= self.prompt_count:
            return None
        return f"{self.prompt_index}/{self.prompt_count} prompts"


@dataclass(frozen=True)
class RunRecord:
    id: int
    kata_id: str
    address: str
    title: str
    deleted: bool
    started_at: datetime
    finished_at: datetime
    manual: bool
    steps: list[StepResult]

    @property
    def outcome(self) -> str:
        """The worst step outcome."""
        return worst([s.outcome for s in self.steps])

    @property
    def duration_s(self) -> int:
        """The sum of the step durations."""
        return sum(s.duration_s for s in self.steps)


@dataclass(frozen=True)
class Summary:
    runs: int
    last_practised: datetime | None
    last_outcome: str | None
    counts: dict[str, int]
    median_s: int | None


@dataclass(frozen=True)
class StatsRow:
    address: str
    summary: Summary
    next_step: int | None
    step_count: int | None


@dataclass(frozen=True)
class Stats:
    rows: list[StatsRow]
    total: Summary
    never: list[str]


def runs(ctx: Ctx, *, where: str = "1", params: tuple[object, ...] = ()) -> list[RunRecord]:
    """Completed runs, oldest first, selected by a condition on `run` and `kata`."""
    rows = ctx.conn.execute(
        f"""
        SELECT run.*, kata.address, kata.title, kata.deleted_at
        FROM run JOIN kata ON kata.id = run.kata_id
        WHERE run.finished_at IS NOT NULL AND ({where})
        ORDER BY run.finished_at, run.id
        """,
        params,
    ).fetchall()
    steps: dict[int, list[StepResult]] = {}
    for a in ctx.conn.execute(
        "SELECT * FROM attempt WHERE state = 'done' ORDER BY run_id, step_index"
    ):
        steps.setdefault(a["run_id"], []).append(
            StepResult(
                run_id=a["run_id"],
                step_index=a["step_index"],
                step_slug=a["step_slug"],
                outcome=a["outcome"],
                duration_s=a["duration_s"],
                note=a["note"],
                revealed=bool(a["revealed"]),
                reported_by=a["reported_by"],
                finished_at=from_text(a["finished_at"]),
                prompt_index=a["prompt_index"],
                prompt_count=a["prompt_count"],
            )
        )
    return [
        RunRecord(
            id=r["id"],
            kata_id=r["kata_id"],
            address=r["address"],
            title=r["title"],
            deleted=r["deleted_at"] is not None,
            started_at=from_text(r["started_at"]),
            finished_at=from_text(r["finished_at"]),
            manual=bool(r["manual"]),
            steps=steps.get(r["id"], []),
        )
        for r in rows
    ]


def history(ctx: Ctx, selector: str | None = None, *, limit: int | None = 20) -> list[RunRecord]:
    """Runs newest first, for all katas, a skillset or a `<skillset>/<kata>`."""
    ctx.katas()
    where, params = "1", ()
    if selector:
        selector = selector.strip("/")
        for part in selector.split("/"):
            validate_name(part)
        if "/" in selector:
            where, params = "kata.address = ?", (selector,)
        else:
            where, params = "kata.address LIKE ?", (f"{selector}/%",)
    newest = list(reversed(runs(ctx, where=where, params=params)))
    return newest if limit is None else newest[:limit]


def add(
    ctx: Ctx,
    address: str,
    outcome: str,
    *,
    duration_s: int,
    at: datetime | None = None,
    note: str = "",
) -> RunRecord:
    """Log a run done without the timer, as one result for the whole kata."""
    check_outcome(outcome)
    if duration_s <= 0:
        raise MiyagiError("a logged run needs a duration, like --duration 25m")
    kata = ctx.kata(address)
    end = at or ctx.clock.now()
    with ctx.conn:
        run_id = ctx.conn.execute(
            "INSERT INTO run (kata_id, started_at, finished_at, step_count, manual) "
            "VALUES (?, ?, ?, 1, 1)",
            (kata.id, to_text(end - timedelta(seconds=duration_s)), to_text(end)),
        ).lastrowid
        ctx.conn.execute(
            "INSERT INTO attempt (run_id, step_index, step_slug, state, duration_s, finished_at, "
            "outcome, reported_by, note) VALUES (?, 1, ?, 'done', ?, ?, ?, 'user', ?)",
            (run_id, MANUAL_STEP, duration_s, to_text(end), outcome, note),
        )
    return _run(ctx, run_id)


def _run(ctx: Ctx, run_id: object) -> RunRecord:
    found = runs(ctx, where="run.id = ?", params=(run_id,))
    if not found:
        raise MiyagiError(f"no run {run_id} in the log")
    return found[0]


def edit(
    ctx: Ctx,
    result_id: str,
    *,
    outcome: str | None = None,
    duration_s: int | None = None,
    note: str | None = None,
) -> RunRecord:
    """Correct a step result, `<run>.<step>`, or a run that has only one."""
    run_part, _, step_part = result_id.partition(".")
    try:
        run = _run(ctx, int(run_part))
        index = int(step_part) if step_part else None
    except ValueError, MiyagiError:
        raise MiyagiError(f"no result {result_id} in the log") from None
    if index is None:
        if len(run.steps) != 1:
            raise MiyagiError(
                f"run {run.id} has {len(run.steps)} steps: pick a step, like {run.id}.1"
            )
        index = run.steps[0].step_index
    if not any(s.step_index == index for s in run.steps):
        raise MiyagiError(f"no result {result_id} in the log")
    if outcome is not None:
        check_outcome(outcome)
    if duration_s is not None and duration_s <= 0:
        raise MiyagiError("a duration must be more than zero")
    changes = {"outcome": outcome, "duration_s": duration_s, "note": note}
    with ctx.conn:
        for column, value in changes.items():
            if value is not None:
                ctx.conn.execute(
                    f"UPDATE attempt SET {column} = ? WHERE run_id = ? AND step_index = ? "
                    "AND state = 'done'",
                    (value, run.id, index),
                )
    return _run(ctx, run.id)


def delete(ctx: Ctx, run_id: int) -> None:
    """Delete a completed run and its results."""
    row = ctx.conn.execute("SELECT finished_at FROM run WHERE id = ?", (run_id,)).fetchone()
    if row is None:
        raise MiyagiError(f"no run {run_id} in the log")
    if row["finished_at"] is None:
        raise MiyagiError(f"run {run_id} is in progress: `miyagi abandon --run` drops it")
    with ctx.conn:
        ctx.conn.execute("DELETE FROM run WHERE id = ?", (run_id,))


def summarise(records: list[RunRecord]) -> Summary:
    """Completed runs, last practised, last outcome, counts per outcome, median duration."""
    ordered = sorted(records, key=lambda r: (r.finished_at, r.id))
    last = ordered[-1] if ordered else None
    return Summary(
        runs=len(ordered),
        last_practised=last.finished_at if last else None,
        last_outcome=last.outcome if last else None,
        counts={o: sum(1 for r in ordered if r.outcome == o) for o in OUTCOMES},
        median_s=int(statistics.median(r.duration_s for r in ordered)) if ordered else None,
    )


def stats(ctx: Ctx, skillset: str | None = None) -> Stats:
    """Summaries per kata, their total, and the katas never practised."""
    if skillset:
        validate_name(skillset)
    katas = [k for k in ctx.katas() if skillset in (None, k.skillset)]
    by_kata: dict[str, list[RunRecord]] = {}
    for record in runs(ctx):
        by_kata.setdefault(record.kata_id, []).append(record)
    progress = sessions.in_progress(ctx)
    rows = []
    for kata in katas:
        p = progress.get(kata.id)
        rows.append(
            StatsRow(
                address=kata.address,
                summary=summarise(by_kata.get(kata.id, [])),
                next_step=p.next_step if p else None,
                step_count=p.step_count if p else None,
            )
        )
    selected = [r for k in katas for r in by_kata.get(k.id, [])]
    return Stats(
        rows=rows,
        total=summarise(selected),
        never=[k.address for k in katas if k.id not in by_kata and not k.draft],
    )
