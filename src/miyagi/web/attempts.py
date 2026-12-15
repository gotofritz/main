"""Attempt controls: start, advance, pause, resume, park, finish, abandon, reveal."""

from starlette.datastructures import FormData
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

from miyagi.durations import parse_duration
from miyagi.services import Ctx, sessions
from miyagi.web.pages import endpoint, redirect, render


@endpoint
def start(_: Request, ctx: Ctx, form: FormData) -> Response:
    """Start or continue a kata."""
    timebox = str(form.get("timebox") or "")
    sessions.start(ctx, str(form["kata"]), timebox_s=parse_duration(timebox) if timebox else None)
    return redirect("/attempt")


@endpoint
def advance(_: Request, ctx: Ctx, __: FormData) -> Response:
    """Move to the active step's next prompt."""
    sessions.advance(ctx)
    return redirect("/attempt")


@endpoint
def pause(_: Request, ctx: Ctx, __: FormData) -> Response:
    """Pause the running attempt."""
    sessions.pause(ctx)
    return redirect("/attempt")


@endpoint
def resume(_: Request, ctx: Ctx, __: FormData) -> Response:
    """Resume the paused attempt."""
    sessions.resume(ctx)
    return redirect("/attempt")


@endpoint
def park(_: Request, ctx: Ctx, __: FormData) -> Response:
    """Park the active attempt."""
    sessions.park(ctx)
    return redirect("/attempt")


@endpoint
def done(_: Request, ctx: Ctx, form: FormData) -> Response:
    """Finish the active step."""
    finished = sessions.done(ctx, str(form.get("outcome", "")), note=str(form.get("note", "")))
    return redirect("/" if finished.run_complete else f"/kata/{finished.attempt.address}")


@endpoint
def abandon(_: Request, ctx: Ctx, form: FormData) -> Response:
    """Abandon the current attempt, or the whole run."""
    kata = str(form.get("kata") or "") or None
    sessions.abandon(ctx, kata, whole_run=bool(form.get("run")))
    return redirect("/attempt")


@endpoint
def reveal(request: Request, ctx: Ctx, _: FormData) -> Response:
    """Show the active step's reference and mark it revealed."""
    return render(request, ctx, "reveal.html", {"files": sessions.reveal(ctx)})


ROUTES = [
    Route(f"/{name}", handler, methods=["POST"])
    for name, handler in (
        ("start", start),
        ("advance", advance),
        ("pause", pause),
        ("resume", resume),
        ("park", park),
        ("done", done),
        ("abandon", abandon),
        ("reveal", reveal),
    )
]
