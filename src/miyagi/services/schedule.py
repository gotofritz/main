"""Leitner boxes folded from the log, due dates, and what to practise next.

Nothing here is stored: correcting the log corrects the schedule.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from miyagi.clock import local
from miyagi.instance import Kata, validate_name
from miyagi.services import Ctx, log, sessions

# Days until review, for boxes 1 to 5.
INTERVALS = (1, 3, 7, 14, 30)


@dataclass(frozen=True)
class Schedule:
    box: int | None
    due: date | None
    """None: never practised, due now."""


@dataclass(frozen=True)
class NextItem:
    kata: Kata
    kind: str
    """`in-progress`, `due` or `new`."""
    schedule: Schedule
    progress: sessions.Progress | None


@dataclass(frozen=True)
class NextList:
    items: list[NextItem]
    soonest: NextItem | None
    """When nothing is listed: the kata due soonest."""


def box_of(outcomes: list[str]) -> int | None:
    """The box after these run outcomes, in time order."""
    box = None
    for outcome in outcomes:
        current = box or 0
        moves = {"wrong": 1, "hard": max(current, 1), "normal": current + 1, "easy": current + 2}
        box = min(moves[outcome], len(INTERVALS))
    return box


def due_on(day: date, box: int) -> date:
    """The day a kata in `box`, last practised on `day`, is due."""
    return day + timedelta(days=INTERVALS[box - 1])


def schedule_of(records: list[log.RunRecord]) -> Schedule:
    """A kata's schedule from its completed runs."""
    ordered = sorted(records, key=lambda r: (r.finished_at, r.id))
    box = box_of([r.outcome for r in ordered])
    if box is None:
        return Schedule(None, None)
    return Schedule(box, due_on(local(ordered[-1].finished_at).date(), box))


def schedules(ctx: Ctx) -> dict[str, Schedule]:
    """Every kata's schedule, by id; a kata with no runs is missing."""
    by_kata: dict[str, list[log.RunRecord]] = {}
    for record in log.runs(ctx):
        by_kata.setdefault(record.kata_id, []).append(record)
    return {kata_id: schedule_of(records) for kata_id, records in by_kata.items()}


def today(ctx: Ctx) -> date:
    """The local date now."""
    return local(ctx.clock.now()).date()


def what_next(ctx: Ctx, *, limit: int = 5, skillset: str | None = None) -> NextList:
    """Runs in progress (parked first), then due (most overdue first), then new (oldest first)."""
    if skillset:
        validate_name(skillset)
    katas = [k for k in ctx.katas() if skillset in (None, k.skillset) and not k.draft]
    progress = sessions.in_progress(ctx)
    plans = schedules(ctx)
    first_seen = dict(ctx.conn.execute("SELECT id, first_seen_at FROM kata").fetchall())
    day = today(ctx)
    started, due, new, later = [], [], [], []
    for kata in katas:
        plan = plans.get(kata.id, Schedule(None, None))
        p = progress.get(kata.id)
        if p is not None:
            started.append(NextItem(kata, "in-progress", plan, p))
        elif plan.due is None:
            new.append(NextItem(kata, "new", plan, None))
        elif plan.due <= day:
            due.append(NextItem(kata, "due", plan, None))
        else:
            later.append(NextItem(kata, "later", plan, None))
    started.sort(key=lambda i: (not i.progress.parked, i.progress.started_at))
    due.sort(key=lambda i: (i.schedule.due, i.kata.address))
    new.sort(key=lambda i: (first_seen[i.kata.id], i.kata.address))
    items = (started + due + new)[:limit]
    soonest = None if items else min(later, key=lambda i: i.schedule.due, default=None)
    return NextList(items=items, soonest=soonest)
