"""Runs and attempts: start, advance, pause, resume, park, finish, abandon, status, reveal.

An attempt is one step, a sitting; it moves through the step's prompts with
`advance`, which leaves the clock alone.

An attempt is running when it is active with an open segment, paused when it
is active without one. Its duration is the sum of its segments.
"""

import shutil
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from miyagi import MiyagiError
from miyagi.clock import from_text
from miyagi.instance import NOT_COPIED, Kata, Prompt, Step
from miyagi.services import Ctx, check_outcome, worst
from miyagi.services.verify import prompt_test_command

ATTEMPT_QUERY = """
    SELECT attempt.*, run.kata_id, run.step_count, kata.address, kata.title
    FROM attempt JOIN run ON run.id = attempt.run_id JOIN kata ON kata.id = run.kata_id
"""


@dataclass(frozen=True)
class AttemptView:
    """An attempt as the user sees it."""

    id: int
    run_id: int
    kata_id: str
    address: str
    title: str
    step_index: int
    step_count: int
    step_slug: str
    prompt_index: int
    prompt_count: int
    state: str
    running: bool
    duration_s: int
    timebox_s: int | None
    timebox_left_s: int | None
    revealed: bool


@dataclass(frozen=True)
class Progress:
    """Where a run in progress stands."""

    run_id: int
    kata_id: str
    next_step: int
    step_count: int
    parked: bool
    active: bool
    started_at: str


@dataclass(frozen=True)
class Started:
    attempt: AttemptView
    prompt: str
    workspace: Path
    continued: bool
    test_command: str


@dataclass(frozen=True)
class Advanced:
    attempt: AttemptView
    prompt: str
    workspace: Path
    test_command: str


@dataclass(frozen=True)
class Finished:
    attempt: AttemptView
    run_complete: bool
    run_outcome: str | None


@dataclass(frozen=True)
class Status:
    active: AttemptView | None
    parked: list[AttemptView]


def workspace(ctx: Ctx, kata: Kata) -> Path:
    """`work/<skillset>/<kata>/`."""
    return ctx.instance.work_dir / kata.skillset / kata.name


def _view(ctx: Ctx, row: sqlite3.Row) -> AttemptView:
    now = ctx.clock.now()
    segments = ctx.conn.execute(
        "SELECT started_at, ended_at FROM segment WHERE attempt_id = ?", (row["id"],)
    ).fetchall()

    def worked(since: str = "") -> int:
        return sum(
            int(((from_text(end) if end else now) - from_text(start)).total_seconds())
            for start, end in segments
            if start >= since
        )

    running = any(end is None for _, end in segments)
    duration = row["duration_s"] if row["state"] == "done" else worked()
    left = None
    if row["timebox_s"] is not None and row["state"] == "active":
        left = row["timebox_s"] - worked(row["sitting_started_at"] or "")
    return AttemptView(
        id=row["id"],
        run_id=row["run_id"],
        kata_id=row["kata_id"],
        address=row["address"],
        title=row["title"],
        step_index=row["step_index"],
        step_count=row["step_count"],
        step_slug=row["step_slug"],
        prompt_index=row["prompt_index"],
        prompt_count=row["prompt_count"],
        state=row["state"],
        running=running,
        duration_s=duration,
        timebox_s=row["timebox_s"],
        timebox_left_s=left,
        revealed=bool(row["revealed"]),
    )


def _attempt(ctx: Ctx, attempt_id: int) -> AttemptView:
    return _view(
        ctx, ctx.conn.execute(f"{ATTEMPT_QUERY} WHERE attempt.id = ?", (attempt_id,)).fetchone()
    )


def _active(ctx: Ctx) -> AttemptView:
    row = ctx.conn.execute(f"{ATTEMPT_QUERY} WHERE state = 'active'").fetchone()
    if row is None:
        raise MiyagiError("no attempt is active; `miyagi start <kata>` starts one")
    return _view(ctx, row)


def describe(attempt: AttemptView) -> str:
    """`python/fizzbuzz step 2/3`, with `, prompt 2/4` in a step of several prompts."""
    text = f"{attempt.address} step {attempt.step_index}/{attempt.step_count}"
    if attempt.prompt_count > 1:
        text += f", prompt {attempt.prompt_index}/{attempt.prompt_count}"
    return text


def status(ctx: Ctx) -> Status:
    """The active attempt and every parked one."""
    rows = ctx.conn.execute(
        f"{ATTEMPT_QUERY} WHERE state IN ('active', 'parked') ORDER BY attempt.id"
    )
    views = [_view(ctx, row) for row in rows]
    active = next((v for v in views if v.state == "active"), None)
    return Status(active=active, parked=[v for v in views if v.state == "parked"])


def in_progress(ctx: Ctx) -> dict[str, Progress]:
    """Runs in progress by kata id."""
    rows = ctx.conn.execute(
        """
        SELECT run.id, run.kata_id, run.step_count, run.started_at,
               (SELECT count(*) FROM attempt a WHERE a.run_id = run.id AND a.state = 'done') AS done,
               (SELECT a.state FROM attempt a WHERE a.run_id = run.id AND a.state <> 'done') AS open
        FROM run WHERE run.finished_at IS NULL
        """
    )
    return {
        row["kata_id"]: Progress(
            run_id=row["id"],
            kata_id=row["kata_id"],
            next_step=row["done"] + 1,
            step_count=row["step_count"],
            parked=row["open"] == "parked",
            active=row["open"] == "active",
            started_at=row["started_at"],
        )
        for row in rows
    }


def start(ctx: Ctx, address: str, *, timebox_s: int | None = None) -> Started:
    """Continue the parked attempt, else start the next step, else a new run."""
    kata = ctx.kata(address)
    active = ctx.conn.execute(f"{ATTEMPT_QUERY} WHERE state = 'active'").fetchone()
    if active is not None:
        view = _view(ctx, active)
        raise MiyagiError(f"{describe(view)} is active; finish, park or abandon it first")
    now = ctx.now_text()
    folder = workspace(ctx, kata)
    progress = in_progress(ctx).get(kata.id)
    with ctx.conn:
        if progress is not None and progress.parked:
            parked = ctx.conn.execute(
                "SELECT id, prompt_index FROM attempt WHERE run_id = ? AND state = 'parked'",
                (progress.run_id,),
            ).fetchone()
            attempt_id = parked["id"]
            step = _step(kata, progress.next_step)
            prompt = _prompt(kata, step, parked["prompt_index"])
            ctx.conn.execute(
                "UPDATE attempt SET state = 'active', timebox_s = ?, sitting_started_at = ? "
                "WHERE id = ?",
                (timebox_s, now, attempt_id),
            )
        else:
            if progress is None:
                run_id = ctx.conn.execute(
                    "INSERT INTO run (kata_id, started_at, step_count) VALUES (?, ?, ?)",
                    (kata.id, now, len(kata.steps)),
                ).lastrowid
                step = _step(kata, 1)
                shutil.rmtree(folder, ignore_errors=True)
            else:
                run_id = progress.run_id
                step = _step(kata, progress.next_step)
            prompt = step.prompts[0]
            attempt_id = ctx.conn.execute(
                "INSERT INTO attempt (run_id, step_index, step_slug, prompt_count, state, "
                "timebox_s, sitting_started_at) VALUES (?, ?, ?, ?, 'active', ?, ?)",
                (run_id, step.index, step.slug, len(step.prompts), timebox_s, now),
            ).lastrowid
            shutil.copytree(
                step.path, folder, ignore=shutil.ignore_patterns(*NOT_COPIED), dirs_exist_ok=True
            )
            _copy_prompt(prompt, folder)
        ctx.conn.execute(
            "INSERT INTO segment (attempt_id, started_at) VALUES (?, ?)", (attempt_id, now)
        )
    assert attempt_id is not None  # an INSERT always has a rowid
    return Started(
        attempt=_attempt(ctx, attempt_id),
        prompt=prompt.text,
        workspace=folder,
        continued=progress is not None and progress.parked,
        test_command=prompt_test_command(kata, step, prompt),
    )


def run_tests(ctx: Ctx) -> bool | None:
    """Run the active prompt's tests in the workspace: passed, or None with no test command."""
    attempt = _active(ctx)
    kata = ctx.kata(attempt.address)
    step = _step(kata, attempt.step_index)
    command = prompt_test_command(kata, step, _prompt(kata, step, attempt.prompt_index))
    if not command:
        return None
    return ctx.run_tests(command, workspace(ctx, kata)) == 0


def _require_passing(ctx: Ctx, what: str) -> None:
    if run_tests(ctx) is False:
        raise MiyagiError(f"the tests fail; fix them, or {what} with --force")


def advance(ctx: Ctx, *, force: bool = False) -> Advanced:
    """Move the active attempt to its step's next prompt once its tests pass; the clock carries on."""
    attempt = _active(ctx)
    if attempt.prompt_index >= attempt.prompt_count:
        raise MiyagiError(
            f"{describe(attempt)} is the last prompt; `miyagi done <outcome>` finishes the step"
        )
    if not force:
        _require_passing(ctx, "advance")
    kata = ctx.kata(attempt.address)
    step = _step(kata, attempt.step_index)
    prompt = _prompt(kata, step, attempt.prompt_index + 1)
    folder = workspace(ctx, kata)
    with ctx.conn:
        ctx.conn.execute(
            "UPDATE attempt SET prompt_index = ? WHERE id = ?", (prompt.index, attempt.id)
        )
        _copy_prompt(prompt, folder)
    return Advanced(
        attempt=_attempt(ctx, attempt.id),
        prompt=prompt.text,
        workspace=folder,
        test_command=prompt_test_command(kata, step, prompt),
    )


def _copy_prompt(prompt: Prompt, folder: Path) -> None:
    """A prompt's files over the user's work, never its reference."""
    shutil.copytree(
        prompt.path, folder, ignore=shutil.ignore_patterns(*NOT_COPIED), dirs_exist_ok=True
    )


def _step(kata: Kata, index: int) -> Step:
    if index > len(kata.steps):
        raise MiyagiError(
            f"step {index} no longer exists in {kata.address}; "
            f"`miyagi abandon --run {kata.address}` drops the run"
        )
    step = kata.steps[index - 1]
    if not step.prompts:
        raise MiyagiError(
            f"step {index} of {kata.address} has no prompts yet; add one with `miyagi prompt add`"
        )
    return step


def _prompt(kata: Kata, step: Step, index: int) -> Prompt:
    if index > len(step.prompts):
        raise MiyagiError(
            f"prompt {index} no longer exists in {kata.address} step {step.index}; "
            f"`miyagi abandon {kata.address}` drops the attempt"
        )
    return step.prompts[index - 1]


def current_prompt(kata: Kata, attempt: AttemptView) -> Prompt:
    """The prompt the attempt is at."""
    return _prompt(kata, _step(kata, attempt.step_index), attempt.prompt_index)


def _close_segment(ctx: Ctx, attempt_id: int) -> None:
    ctx.conn.execute(
        "UPDATE segment SET ended_at = ? WHERE attempt_id = ? AND ended_at IS NULL",
        (ctx.now_text(), attempt_id),
    )


def pause(ctx: Ctx) -> AttemptView:
    """Pause the running attempt."""
    attempt = ctx.conn.execute(f"{ATTEMPT_QUERY} WHERE state = 'active'").fetchone()
    if attempt is None or not _view(ctx, attempt).running:
        raise MiyagiError("no attempt is running")
    with ctx.conn:
        _close_segment(ctx, attempt["id"])
    return _attempt(ctx, attempt["id"])


def resume(ctx: Ctx) -> AttemptView:
    """Resume the paused attempt."""
    attempt = ctx.conn.execute(f"{ATTEMPT_QUERY} WHERE state = 'active'").fetchone()
    if attempt is None or _view(ctx, attempt).running:
        raise MiyagiError("no attempt is paused")
    with ctx.conn:
        ctx.conn.execute(
            "INSERT INTO segment (attempt_id, started_at) VALUES (?, ?)",
            (attempt["id"], ctx.now_text()),
        )
    return _attempt(ctx, attempt["id"])


def park(ctx: Ctx) -> AttemptView:
    """End the sitting without an outcome; the attempt stays on its step."""
    attempt = _active(ctx)
    with ctx.conn:
        _close_segment(ctx, attempt.id)
        ctx.conn.execute(
            "UPDATE attempt SET state = 'parked', timebox_s = NULL WHERE id = ?", (attempt.id,)
        )
    return _attempt(ctx, attempt.id)


def done(ctx: Ctx, outcome: str, *, note: str = "", force: bool = False) -> Finished:
    """Finish the active attempt once its tests pass (any time if `wrong`).

    Finishing the last step completes the run.
    """
    check_outcome(outcome)
    attempt = _active(ctx)
    if not force and outcome != "wrong":
        _require_passing(ctx, "finish")
    with ctx.conn:
        _close_segment(ctx, attempt.id)
        ended = ctx.conn.execute(
            "SELECT max(ended_at) FROM segment WHERE attempt_id = ?", (attempt.id,)
        ).fetchone()[0]
        ctx.conn.execute(
            "UPDATE attempt SET state = 'done', outcome = ?, note = ?, reported_by = 'user', "
            "duration_s = ?, finished_at = ?, timebox_s = NULL WHERE id = ?",
            (outcome, note, attempt.duration_s, ended, attempt.id),
        )
        complete = attempt.step_index >= attempt.step_count
        run_outcome = None
        if complete:
            ctx.conn.execute("UPDATE run SET finished_at = ? WHERE id = ?", (ended, attempt.run_id))
            outcomes = ctx.conn.execute(
                "SELECT outcome FROM attempt WHERE run_id = ?", (attempt.run_id,)
            ).fetchall()
            run_outcome = worst([o for (o,) in outcomes])
    return Finished(
        attempt=_attempt(ctx, attempt.id), run_complete=complete, run_outcome=run_outcome
    )


def abandon(ctx: Ctx, address: str | None = None, *, whole_run: bool = False) -> str:
    """Discard the current attempt of the active or named kata, or its whole run."""
    if address is None:
        active = ctx.conn.execute(f"{ATTEMPT_QUERY} WHERE state = 'active'").fetchone()
        progress = in_progress(ctx).get(active["kata_id"]) if active else None
        name = active["address"] if active else ""
    else:
        kata = ctx.kata(address)
        progress = in_progress(ctx).get(kata.id)
        name = kata.address
    if progress is None or not (whole_run or progress.parked or progress.active):
        raise MiyagiError("nothing to abandon")
    with ctx.conn:
        if whole_run:
            ctx.conn.execute("DELETE FROM run WHERE id = ?", (progress.run_id,))
            return f"Abandoned the run of {name}"
        ctx.conn.execute(
            "DELETE FROM attempt WHERE run_id = ? AND state <> 'done'", (progress.run_id,)
        )
    return f"Abandoned {name} step {progress.next_step}/{progress.step_count}"


def reveal(ctx: Ctx) -> list[tuple[str, str]]:
    """The active step's reference files; marks the attempt as revealed."""
    attempt = _active(ctx)
    kata = ctx.kata(attempt.address)
    step = _step(kata, attempt.step_index)
    files = _prompt(kata, step, attempt.prompt_index).reference_files()
    if not files:
        raise MiyagiError(f"{describe(attempt)} has no reference implementation")
    with ctx.conn:
        ctx.conn.execute("UPDATE attempt SET revealed = 1 WHERE id = ?", (attempt.id,))
    return files
