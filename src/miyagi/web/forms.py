"""Forms: create, move and delete katas, manage steps, add and correct the log."""

from datetime import datetime

from starlette.datastructures import FormData
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

from miyagi import MiyagiError
from miyagi.durations import parse_duration
from miyagi.services import Ctx, catalogue, log
from miyagi.web.pages import address, endpoint, redirect


def _text(form: FormData, key: str) -> str:
    return str(form.get(key) or "").strip()


def _number(form: FormData, key: str) -> int:
    try:
        return int(_text(form, key))
    except ValueError:
        raise MiyagiError(f"{key} must be a number") from None


def _confirmed(form: FormData) -> None:
    if not form.get("confirm"):
        raise MiyagiError("tick the box to confirm")


@endpoint
def new(_: Request, ctx: Ctx, form: FormData) -> Response:
    """Create a kata."""
    kata = catalogue.new_kata(
        ctx,
        _text(form, "kata"),
        title=_text(form, "title") or None,
        description=_text(form, "description"),
        language=_text(form, "language"),
        test_command=_text(form, "test_command"),
    )
    return redirect(f"/kata/{kata.address}")


@endpoint
def move(request: Request, ctx: Ctx, form: FormData) -> Response:
    """Move or rename a kata."""
    kata = catalogue.move_kata(ctx, address(request), _text(form, "target"))
    return redirect(f"/kata/{kata.address}")


@endpoint
def remove(request: Request, ctx: Ctx, form: FormData) -> Response:
    """Delete a kata once confirmed."""
    _confirmed(form)
    catalogue.remove_kata(ctx, address(request))
    return redirect("/")


@endpoint
def step_add(request: Request, ctx: Ctx, form: FormData) -> Response:
    """Add a step."""
    position = _number(form, "at") if _text(form, "at") else None
    catalogue.add_step(ctx, address(request), _text(form, "slug"), position=position)
    return redirect(f"/kata/{address(request)}")


@endpoint
def step_move(request: Request, ctx: Ctx, form: FormData) -> Response:
    """Move a step."""
    catalogue.move_step(
        ctx, address(request), from_position=_number(form, "from"), to_position=_number(form, "to")
    )
    return redirect(f"/kata/{address(request)}")


@endpoint
def step_remove(request: Request, ctx: Ctx, form: FormData) -> Response:
    """Remove a step."""
    catalogue.remove_step(ctx, address(request), _number(form, "position"))
    return redirect(f"/kata/{address(request)}")


@endpoint
def log_add(_: Request, ctx: Ctx, form: FormData) -> Response:
    """Log a run done without the timer."""
    if not _text(form, "duration"):
        raise MiyagiError("a logged run needs a duration, like 25m")
    at = datetime.fromisoformat(_text(form, "at")).astimezone() if _text(form, "at") else None
    log.add(
        ctx,
        _text(form, "kata"),
        _text(form, "outcome"),
        duration_s=parse_duration(_text(form, "duration")),
        at=at,
        note=_text(form, "note"),
    )
    return redirect("/log")


@endpoint
def log_edit(_: Request, ctx: Ctx, form: FormData) -> Response:
    """Correct a step result."""
    duration = _text(form, "duration")
    log.edit(
        ctx,
        _text(form, "id"),
        outcome=_text(form, "outcome") or None,
        duration_s=parse_duration(duration) if duration else None,
        note=str(form["note"]) if "note" in form else None,
    )
    return redirect("/log")


@endpoint
def log_remove(_: Request, ctx: Ctx, form: FormData) -> Response:
    """Delete a run once confirmed."""
    _confirmed(form)
    log.delete(ctx, _number(form, "run"))
    return redirect("/log")


ROUTES = [
    Route(path, handler, methods=["POST"])
    for path, handler in (
        ("/new", new),
        ("/kata/{skillset}/{name}/mv", move),
        ("/kata/{skillset}/{name}/rm", remove),
        ("/kata/{skillset}/{name}/steps/add", step_add),
        ("/kata/{skillset}/{name}/steps/mv", step_move),
        ("/kata/{skillset}/{name}/steps/rm", step_remove),
        ("/log/add", log_add),
        ("/log/edit", log_edit),
        ("/log/rm", log_remove),
    )
]
